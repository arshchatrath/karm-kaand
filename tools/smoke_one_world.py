"""Walk every city threshold using the built World mode and the real player motor."""
import argparse
from functools import partial
import json
import math
from pathlib import Path
import threading

from playwright.sync_api import sync_playwright

from place import ROOT, fair_lock, file_lock
from smoke import AssetServer, Handler, frames
from smoke_street import DONE, open_guest


WALKS = [
    ("east", (20.5, -21), (76, -9), "road"),
    ("upper", (-43.9, 26.3), (-43.9, 30.1), "road"),
    ("vijay-nagar", (-27.15, -9.5), (-27.15, -5.5), "basti"),
    ("kabirs-room", (-27.8, 6.3), (-29.5, 6.3), "basti"),
    ("junkyard", (-12, 38.3), (-12, 43.4), "junkyard"),
    ("den", (21, 38.3), (21, 43.4), "site"),
    ("side-gap", (-12, 44.2), (21, 43.4), "site"),
    ("house", (49, -3.1), (49, 10.6), "house"),
    ("office", (96, -3.1), (96, 11.45), "office"),
    ("hall", (56, -14.9), (56, -29.65), "hall"),
    ("studio", (103, -14.9), (103, -29.5), "studio"),
    ("platform", (116.65, -9), (125.25, -9), "platform"),
]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("build", nargs="?", type=Path, default=ROOT / "dist")
    parser.add_argument("--evidence", type=Path, default=ROOT / "qa" / "one-world" / "walks")
    parser.add_argument("--only", nargs="+")
    parser.add_argument("--night", action="store_true")
    parser.add_argument("--dusk", action="store_true")
    parser.add_argument("--ride", action="store_true")
    args = parser.parse_args()
    args.evidence.mkdir(parents=True, exist_ok=True)
    server = AssetServer(("127.0.0.1", 0), partial(Handler, directory=str(args.build)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/"
    errors, account, results, navigation = [], set(), {}, []
    walks = [walk for walk in WALKS if not args.only or walk[0] in args.only]
    try:
        with fair_lock("bake"), file_lock("browser"), sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel="msedge", headless=True, args=["--force_high_performance_gpu"])
            context, page = open_guest(browser, url, errors, account)
            page.on("framenavigated", lambda frame: navigation.append(frame.url) if frame == page.main_frame else None)
            page.on("crash", lambda _: errors.append("Edge renderer crashed"))
            page.add_init_script(DONE + ("""
                localStorage.removeItem('margin.mission.office');
                localStorage.removeItem('karm-kaand:exam-morning');
                localStorage.setItem('karm-kaand:journey', JSON.stringify({v:1, visited:true, job:true}));
            """ if args.night else """
                localStorage.removeItem('margin.mission.office');
                localStorage.removeItem('karm-kaand:exam-morning');
                localStorage.setItem('karm-kaand:journey', JSON.stringify({v:1, visited:true}));
            """ if args.dusk else ''))
            page.goto(url + "?scene=street&quality=base&levels=1")
            page.wait_for_function("window.__cam?.getScene().metadata?.world && document.body.dataset.ready", timeout=90000)
            begin = page.url
            print("Loaded", begin, flush=True)

            def move(target):
                at = page.evaluate("[__cam.position.x, __cam.position.z]")
                yaw = math.atan2(target[0] - at[0], target[1] - at[1])
                page.evaluate("a => __cam.rotation.set(0, a, 0)", yaw)
                page.keyboard.down("w")
                try:
                    page.wait_for_function("p => Math.hypot(__cam.position.x-p[0],__cam.position.z-p[1]) < .36",
                                           arg=target, timeout=max(12000, (math.dist(at, target) / 1.55 + 12) * 1000))
                finally:
                    page.keyboard.up("w")
                frames(page, 9)

            for name, start, goal, destination in walks:
                try:
                    corners = [(28, -21), (28, -9)] if name == "east" else []
                    if name == "side-gap":
                        corners = [(13.9, 44.2), (13.9, 46.1), (21, 46.1)]
                    page.evaluate("""([start, goal]) => {
                      const world = __cam.getScene().metadata.world
                      __cam.position.set(start[0], 1.6, start[1])
                      world.tick(...start, 0)
                      __cam.rotation.set(0, Math.atan2(goal[0]-start[0], goal[1]-start[1]), 0)
                    }""", [start, corners[0] if corners else goal])
                    page.wait_for_function("p => __cam.getScene().metadata.world.terrain.levels.clear(0, ...p)", arg=start)
                    frames(page, 9)
                    page.screenshot(path=str(args.evidence / (name + "-before.png")))
                    for point in [*corners, goal]:
                        move(point)
                    arrived = page.evaluate("p => __cam.getScene().metadata.world.getLocation(...p)", goal)
                    expected = 'basti-night' if args.night and destination == 'basti' else destination
                    assert arrived == expected, arrived
                    page.screenshot(path=str(args.evidence / (name + "-after.png")))
                    for point in [*reversed(corners), start]:
                        move(point)
                    assert page.url == begin
                    results[name] = "walked both ways"
                except Exception as error:
                    at = page.evaluate("[__cam.position.x, __cam.position.z]")
                    results[name] = f"failed at {at}: {str(error).splitlines()[0]}"
                    page.screenshot(path=str(args.evidence / (name + "-failure.png")))
                print(name, results[name], flush=True)
            if args.ride:
                try:
                    page.evaluate("""() => {
                      __cam.position.set(6.6,1.6,-15.5)
                      __cam.rotation.set(0,0,0)
                    }""")
                    frames(page, 12)
                    page.keyboard.press("e")
                    ride = page.locator('#ride-menu button[data-to="road"]')
                    ride.wait_for(state="visible", timeout=8000)
                    ride.click()
                    page.wait_for_function("__cam.position.x > 35 && __cam.position.x < 65", timeout=40000)
                    page.screenshot(path=str(args.evidence / "auto-in-transit.png"))
                    page.wait_for_function("Math.hypot(__cam.position.x-76,__cam.position.z+4.2) < .14", timeout=40000)
                    assert page.url == begin
                    results["auto"] = "rode in the same scene"
                except Exception as error:
                    results["auto"] = f"failed: {str(error).splitlines()[0]}"
                print("auto", results["auto"], flush=True)
            context.close()
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
        (args.evidence / "report.json").write_text(json.dumps({"walks": results, "errors": errors, "navigation": navigation}, indent=2))
    raise SystemExit(bool(errors) or len(results) != len(walks) + args.ride or any(value.startswith("failed") for value in results.values()))


if __name__ == "__main__":
    main()
