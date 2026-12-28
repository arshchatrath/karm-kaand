import {
    ArcRotateCamera, Color3, Color4, DirectionalLight, Engine, HemisphericLight,
    ImageProcessingConfiguration, Material, Matrix, Mesh, PBRMaterial, Scene,
    ShadowGenerator, Texture, TransformNode, Vector3, VertexData,
} from '@babylonjs/core';
import '@babylonjs/core/Rendering/subSurfaceSceneComponent.js';

const assetPath = '/qa/face/';
const views = {
    close: [74, 88, 0.445, 0.191],
    'three-quarter': [43, 87, 0.55, 0.182],
    profile: [3, 88, 0.71, 0.174],
};
const radians = degrees => degrees * Math.PI / 180;

// This fixture's asset adapter maps source materials onto reusable shading roles.
// The installed Babylon package contains the engine but no glTF loader.
async function loadFixture(scene) {
    const response = await fetch(assetPath + 'head.glb');
    if (!response.ok) throw new Error('Prepare the local head with python tools/face.py --prepare.');
    const bytes = await response.arrayBuffer();
    const header = new DataView(bytes);
    if (header.getUint32(0, true) !== 0x46546c67 || header.getUint32(4, true) !== 2) {
        throw new Error('Expected the prepared GLB v2 head.');
    }
    const jsonLength = header.getUint32(12, true);
    const gltf = JSON.parse(new TextDecoder().decode(new Uint8Array(bytes, 20, jsonLength)));
    const binaryStart = 28 + jsonLength;
    function read(index, components) {
        const accessor = gltf.accessors[index];
        const view = gltf.bufferViews[accessor.bufferView];
        const Type = {5125: Uint32Array, 5126: Float32Array}[accessor.componentType];
        if (!Type || accessor.sparse || (view.byteStride && view.byteStride !== components * 4)) {
            throw new Error('Unsupported accessor in the prepared head.');
        }
        return new Type(bytes, binaryStart + (view.byteOffset ?? 0) + (accessor.byteOffset ?? 0),
            accessor.count * components);
    }
    function texture(info, gammaSpace = false) {
        const image = gltf.images[gltf.textures[info.index].source];
        const view = gltf.bufferViews[image.bufferView];
        const data = new Uint8Array(bytes, binaryStart + view.byteOffset, view.byteLength);
        const url = URL.createObjectURL(new Blob([data], { type: image.mimeType }));
        const map = new Texture(url, scene, {
            invertY: false, samplingMode: Texture.TRILINEAR_SAMPLINGMODE,
            onLoad: () => URL.revokeObjectURL(url),
            onError: () => URL.revokeObjectURL(url),
        });
        map.gammaSpace = gammaSpace;
        map.anisotropicFilteringLevel = 8;
        return map;
    }

    const roles = ['skin', 'hair', 'beard'];
    const materials = gltf.materials.map((source, index) => {
        const pbr = source.pbrMetallicRoughness;
        const material = new PBRMaterial(roles[index], scene);
        material.albedoTexture = texture(pbr.baseColorTexture, true);
        material.metallicTexture = texture(pbr.metallicRoughnessTexture);
        material.bumpTexture = texture(source.normalTexture);
        material.invertNormalMapY = true;
        material.metallic = 0;
        material.roughness = 1;
        material.useRoughnessFromMetallicTextureAlpha = false;
        material.useRoughnessFromMetallicTextureGreen = true;
        material.useMetallnessFromMetallicTextureBlue = true;
        if (index === 0) shadeSkin(material, scene);
        else shadeCards(material, roles[index]);
        return material;
    });
    const meshes = [];
    function visit(index, parent) {
        const data = gltf.nodes[index];
        const node = new TransformNode(data.name, scene);
        node.parent = parent;
        if (data.matrix) node.setPreTransformMatrix(Matrix.FromArray(data.matrix));
        if (data.mesh !== undefined) {
            for (const primitive of gltf.meshes[data.mesh].primitives) {
                const mesh = new Mesh(parent?.name ?? data.name, scene);
                const vertices = new VertexData();
                vertices.positions = read(primitive.attributes.POSITION, 3);
                vertices.normals = read(primitive.attributes.NORMAL, 3);
                vertices.tangents = read(primitive.attributes.TANGENT, 4);
                vertices.uvs = read(primitive.attributes.TEXCOORD_0, 2);
                vertices.indices = read(primitive.indices, 1);
                vertices.applyToMesh(mesh);
                mesh.sideOrientation = Material.CounterClockWiseSideOrientation;
                mesh.parent = node;
                mesh.material = materials[primitive.material];
                mesh.receiveShadows = true;
                // The opaque-looking cap made the cheek boundary more abrupt.
                if (parent?.name === 'Head_Beard_Cap') mesh.setEnabled(false);
                meshes.push(mesh);
            }
        }
        data.children?.forEach(child => visit(child, node));
    }
    gltf.scenes[gltf.scene ?? 0].nodes.forEach(index => visit(index, null));
    return { meshes, materials };
}

function shadeSkin(material, scene) {
    material.albedoColor = new Color3(0.76, 0.61, 0.51);
    material.indexOfRefraction = 1.42;
    material.specularIntensity = 0.47;
    material.bumpTexture.level = 0.9;
    material.clearCoat.isEnabled = true;
    material.clearCoat.intensity = 0.10;
    material.clearCoat.roughness = 0.39;
    material.clearCoat.indexOfRefraction = 1.42;

    const detail = new Texture(assetPath + 'pores.webp', scene);
    detail.gammaSpace = false;
    detail.uScale = detail.vScale = 11;
    detail.anisotropicFilteringLevel = 8;
    material.detailMap.texture = detail;
    material.detailMap.diffuseBlendLevel = 0.16;
    material.detailMap.bumpLevel = 0.45;
    material.detailMap.roughnessBlendLevel = 0.25;
    material.detailMap.isEnabled = true;

    const prePass = scene.enableSubSurfaceForPrePass();
    if (prePass) {
        prePass.metersPerUnit = 1;
        material.subSurface.isScatteringEnabled = true;
        material.subSurface.scatteringDiffusionProfile = new Color3(0.0015, 0.00065, 0.00035);
    }
    material.subSurface.isTranslucencyEnabled = true;
    material.subSurface.translucencyIntensity = 0.14;
    material.subSurface.minimumThickness = 0.001;
    material.subSurface.maximumThickness = 0.008;
    material.subSurface.diffusionDistance = new Color3(0.008, 0.003, 0.001);
    material.subSurface.tintColor = new Color3(1, 0.42, 0.27);
    material.subSurface.tintColorAtDistance = 0.006;
}

function shadeCards(material, role) {
    material.albedoTexture.hasAlpha = true;
    material.useAlphaFromAlbedoTexture = true;
    material.transparencyMode = Material.MATERIAL_ALPHATESTANDBLEND;
    material.alphaCutOff = 0.05;
    material.backFaceCulling = false;
    material.twoSidedLighting = true;
    material.albedoColor = role === 'hair' ? new Color3(0.48, 0.41, 0.37) :
        new Color3(0.59, 0.49, 0.43);
    material.specularIntensity = 0.5;
    material.anisotropy.isEnabled = true;
    material.anisotropy.intensity = 0.55;
    material.anisotropy.direction.set(0, 1);
}

function directional(scene, name, position, aim, color, intensity) {
    const light = new DirectionalLight(name, aim.subtract(position).normalize(), scene);
    light.position = position;
    light.diffuse = color;
    light.specular = color;
    light.intensity = intensity;
    return light;
}

async function start() {
    if (!import.meta.env.DEV) throw new Error('The face fixture is available on the dev server.');
    const canvas = document.querySelector('canvas');
    const engine = new Engine(canvas, true, { preserveDrawingBuffer: true }, false);
    const scene = new Scene(engine);
    scene.useRightHandedSystem = true;
    scene.clearColor = Color4.FromHexString('#35251CFF');
    const grade = scene.imageProcessingConfiguration;
    grade.toneMappingEnabled = true;
    grade.toneMappingType = ImageProcessingConfiguration.TONEMAPPING_ACES;
    grade.exposure = 1.02;
    grade.contrast = 1.04;
    const view = new URLSearchParams(location.search).get('view');
    const [azimuth, elevation, radius, height] = views[view] ?? views.close;
    const target = new Vector3(0.002, height, 0.033);
    const camera = new ArcRotateCamera('Portrait', radians(azimuth), radians(elevation),
        radius, target, scene);
    camera.fov = 0.395;
    camera.minZ = 0.06;
    camera.maxZ = 5;
    camera.lowerRadiusLimit = 0.3;
    camera.upperRadiusLimit = 1.3;
    camera.attachControl(canvas, true);

    const key = directional(scene, 'Warm key', new Vector3(0.49, 0.41, 0.38), target,
        new Color3(1, 0.90, 0.79), 3.35);
    key.shadowMinZ = 0.05;
    key.shadowMaxZ = 1.2;
    key.shadowOrthoScale = 0;
    key.autoUpdateExtends = false;
    key.orthoLeft = key.orthoBottom = -0.22;
    key.orthoRight = key.orthoTop = 0.22;
    const shadows = new ShadowGenerator(1024, key);
    shadows.useContactHardeningShadow = true;
    shadows.transparencyShadow = true;
    shadows.enableSoftTransparentShadow = true;
    shadows.contactHardeningLightSizeUVRatio = 0.145;
    shadows.bias = 0.00065;
    shadows.normalBias = 0.001;
    directional(scene, 'Cool fill', new Vector3(-0.35, 0.32, 0.32), target,
        new Color3(0.52, 0.66, 1), 0.36);
    directional(scene, 'Rim', new Vector3(-0.27, 0.43, -0.25), target,
        new Color3(0.96, 0.78, 0.64), 1.1);
    const bounce = new HemisphericLight('Room bounce', new Vector3(0.1, 1, 0.05), scene);
    bounce.diffuse = new Color3(0.72, 0.67, 0.62);
    bounce.groundColor = new Color3(0.23, 0.18, 0.15);
    bounce.specular = Color3.Black();
    bounce.intensity = 0.26;

    const { meshes, materials } = await loadFixture(scene);
    for (const mesh of meshes.filter(mesh => mesh.isEnabled())) shadows.addShadowCaster(mesh);
    await scene.whenReadyAsync();
    addEventListener('resize', () => engine.resize());
    addEventListener('pagehide', () => engine.dispose(), { once: true });
    engine.runRenderLoop(() => scene.render());
    await new Promise(resolve => scene.onAfterRenderObservable.addOnce(resolve));
    window.faceStudy = { engine, scene, camera, status: () => ({
        triangles: meshes.filter(mesh => mesh.isEnabled())
            .reduce((total, mesh) => total + mesh.getTotalIndices() / 3, 0),
        materials: materials.map(material => material.name),
        prePass: scene.prePassRenderer?.enabled ?? false,
        webGL: engine.webGLVersion,
    }) };
    document.querySelector('#status').hidden = true;
    document.body.dataset.ready = 'true';
}

start().catch(error => {
    console.error(error);
    document.querySelector('#status').textContent = error.message;
    document.body.dataset.error = error.message;
});
