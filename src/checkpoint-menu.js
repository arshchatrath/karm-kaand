const timestamp = new Intl.DateTimeFormat(undefined, { dateStyle: 'medium', timeStyle: 'short' })

function checkpointButton(checkpoint, confirmRestore) {
  const row = document.createElement('li')
  const button = document.createElement('button')
  const info = document.createElement('div')
  const label = document.createElement('strong')
  const details = document.createElement('small')
  const time = document.createElement('time')
  const kind = document.createElement('em')
  const date = new Date(checkpoint.at)

  button.type = 'button'
  button.dataset.checkpointAction = 'restore'
  label.textContent = checkpoint.label
  const scene = checkpoint.scene.replaceAll('-', ' ')
  details.append(scene.charAt(0).toUpperCase() + scene.slice(1), ' · ')
  if (Number.isFinite(date.getTime())) {
    time.dateTime = date.toISOString()
    time.textContent = timestamp.format(date)
    details.append(time)
  } else {
    details.append('Time unavailable')
  }
  kind.textContent = checkpoint.manual ? 'Manual' : 'Auto'
  info.append(label, details)
  button.append(info, kind)
  row.append(button)
  button.addEventListener('click', () => confirmRestore(checkpoint))
  return row
}

export function mountCheckpointMenu(after, checkpoints) {
  after.insertAdjacentHTML('afterend', `
    <div id="pause-checkpoints">
      <section class="checkpoint-panel" aria-labelledby="checkpoint-title" hidden>
        <h3 id="checkpoint-title">Checkpoints</h3>
        <button type="button" data-checkpoint-action="continue" disabled>Continue latest</button>
        <ul class="checkpoint-list" aria-label="Saved checkpoints"></ul>
        <p class="checkpoint-empty">No checkpoints yet.</p>
        <div class="checkpoint-actions">
          <button type="button" data-checkpoint-action="save">Save now</button>
          <button type="button" data-checkpoint-action="new">New game</button>
        </div>
        <p class="checkpoint-status" role="status"></p>
      </section>
      <div id="player-account"></div>
      <dialog id="checkpoint-confirm" aria-labelledby="checkpoint-confirm-title" aria-describedby="checkpoint-confirm-copy">
        <h3 id="checkpoint-confirm-title"></h3>
        <p id="checkpoint-confirm-copy"></p>
        <div class="checkpoint-actions">
          <button type="button" data-checkpoint-action="cancel" autofocus>Cancel</button>
          <button type="button" data-checkpoint-action="confirm"></button>
        </div>
        <p class="checkpoint-status" role="status"></p>
      </dialog>
    </div>`)

  const root = after.nextElementSibling
  const panel = root.querySelector('.checkpoint-panel')
  const list = panel.querySelector('.checkpoint-list')
  const empty = panel.querySelector('.checkpoint-empty')
  const status = panel.querySelector('.checkpoint-status')
  const confirmation = root.querySelector('#checkpoint-confirm')
  const confirmationStatus = confirmation.querySelector('.checkpoint-status')
  const action = name => root.querySelector(`[data-checkpoint-action="${name}"]`)
  const latest = action('continue')
  const confirm = action('confirm')
  let pending
  let navigating = false
  let entries = []

  function refresh(message = '') {
    if (!checkpoints) return
    try {
      entries = checkpoints.list()
    } catch {
      entries = []
      message ||= 'Checkpoints could not be loaded.'
    }
    latest.disabled = !entries.length
    list.replaceChildren(...entries.map(checkpoint => checkpointButton(checkpoint, confirmRestore)))
    list.scrollTop = 0
    empty.hidden = Boolean(entries.length)
    status.textContent = message
  }

  function ask(title, copy, verb, run, failure) {
    pending = { run, failure }
    confirmation.querySelector('h3').textContent = title
    confirmation.querySelector('#checkpoint-confirm-copy').textContent = copy
    confirmationStatus.textContent = ''
    confirm.textContent = verb
    confirmation.showModal()
    action('cancel').focus()
  }

  function confirmRestore(checkpoint) {
    ask('Restore checkpoint?', `Load “${checkpoint.label}”? Progress since your last save may be lost.`,
      'Restore', () => checkpoints.restore(checkpoint.id), 'Could not restore this checkpoint.')
  }

  function dismissConfirmation() {
    if (!confirmation.open) return false
    if (!navigating) confirmation.close()
    return true
  }

  const attempt = run => {
    try { return run() } catch { return false }
  }

  if (checkpoints) {
    panel.hidden = false
    latest.addEventListener('click', () => { if (entries.length) confirmRestore(entries[0]) })
    action('save').addEventListener('click', () => {
      refresh(attempt(() => checkpoints.save()) ? 'Checkpoint saved.' : 'Could not save a checkpoint.')
    })
    action('new').addEventListener('click', () => {
      ask('Start a new game?', 'Begin a new playthrough? Your current progress may be lost.',
        'New game', () => checkpoints.newGame(), 'Could not start a new game.')
    })
    action('cancel').addEventListener('click', dismissConfirmation)
    confirmation.addEventListener('cancel', event => {
      event.preventDefault()
      dismissConfirmation()
    })
    confirm.addEventListener('click', () => {
      if (navigating || !pending) return
      navigating = attempt(pending.run)
      confirmationStatus.textContent = navigating ? 'Loading…' : pending.failure
    })
  }

  return {
    refresh,
    dismissConfirmation,
    contains: target => target instanceof Node && root.contains(target),
    playerAccount: root.querySelector('#player-account'),
  }
}
