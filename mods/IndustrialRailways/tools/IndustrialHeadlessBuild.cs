// Headless build for the Industrial Railways pack. Copied by tools/build.sh into the ADK at
// Assets/Scripts/AssetPack/Editor/ so it compiles into AssetPack.Editor.
//
// Unity.exe -batchmode -quit -projectPath <adk> -executeMethod AssetPack.Editor.IndustrialHeadlessBuild.Run
//           -packDir IndustrialRailways -modDev <Documents/Railroader/ModDev>
//
// Steps: texture import settings -> car materials (shared car shader; the game swaps in its
// paint-map capable shader at load) -> FBX material remap -> one prefab per model with a
// MaterialMap (RendererGroup components look materials up by name), colliders, and for the
// locomotive its pivots, Animator and clips (from the -clips.json keyframes) -> BuildBundles.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Reflection;
using AssetPack.Common.Components;
using UnityEditor;
using UnityEngine;

namespace AssetPack.Editor
{
    public static class IndustrialHeadlessBuild
    {
        const string CarShader = "Assets/SharedPacks/shared/Shader/Standard Car Shader Metallic (Shared).shadergraph";
        const int CarLayer = 8;   // layer of the base-game locos' colliders

        static string Arg(string key)
        {
            var a = Environment.GetCommandLineArgs();
            var i = Array.IndexOf(a, key);
            return i >= 0 && i + 1 < a.Length ? a[i + 1] : null;
        }

        public static void Run()
        {
            try
            {
                var dir = Arg("-packDir") ?? throw new Exception("-packDir missing");
                var modDev = Arg("-modDev") ?? throw new Exception("-modDev missing");
                var root = $"{AssetPackEditorStore.LocalBasePath}/{dir}".Replace('\\', '/');
                AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);

                ImportTextures(root + "/Textures");
                
                var mats = MakeMaterials(root);
                MakePrefabs(root, mats);
                AssetDatabase.SaveAssets();
                AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);

                Build(dir, modDev);
                Debug.Log("HEADLESS BUILD OK");
                EditorApplication.Exit(0);
            }
            catch (Exception e)
            {
                Debug.LogError("HEADLESS BUILD FAILED: " + e);
                EditorApplication.Exit(1);
            }
        }

        static void ImportTextures(string folder)
        {
            foreach (var guid in AssetDatabase.FindAssets("t:Texture2D", new[] { folder }))
            {
                var path = AssetDatabase.GUIDToAssetPath(guid);
                var ti = (TextureImporter)AssetImporter.GetAtPath(path);
                var file = Path.GetFileName(path);
                var normal = file.Contains("normal");
                var linear = normal || file.StartsWith("mgs") || file.Contains("paintmap");
                ti.textureType = normal ? TextureImporterType.NormalMap : TextureImporterType.Default;
                ti.sRGBTexture = !linear;
                ti.alphaSource = TextureImporterAlphaSource.FromInput;
                ti.alphaIsTransparency = false;
                ti.mipmapEnabled = true;
                ti.wrapMode = TextureWrapMode.Clamp;
                if (normal && !file.StartsWith("flat"))
                    ti.maxTextureSize = 4096;      // seams and rivets need the texels
                if (file.StartsWith("ir-") || file.StartsWith("mgs_ir-"))
                {
                    // baked surface textures (blender/texbake.py): crunched, or the Bundle grows
                    // past 120 MB; the mask (AO, metallic, smoothness) is soft and needs half the texels
                    ti.crunchedCompression = true;
                    ti.compressionQuality = 70;
                    ti.maxTextureSize = file.StartsWith("mgs_") ? 1024 : 4096;
                }
                if (file.Contains("paintmap"))
                {
                    // zone edges must stay crisp: no block compression smearing
                    ti.textureCompression = TextureImporterCompression.Uncompressed;
                    ti.filterMode = FilterMode.Bilinear;
                    ti.maxTextureSize = 2048;
                }
                ti.SaveAndReimport();
            }
        }

        static Dictionary<string, Material> MakeMaterials(string root)
        {
            var shader = AssetDatabase.LoadAssetAtPath<Shader>(CarShader)
                         ?? throw new Exception("shared car shader not found at " + CarShader);
            var matDir = root + "/Materials";
            if (!AssetDatabase.IsValidFolder(matDir))
                AssetDatabase.CreateFolder(root, "Materials");
            Texture2D Tex(string n) => AssetDatabase.LoadAssetAtPath<Texture2D>($"{root}/Textures/{n}.png")
                                       ?? throw new Exception($"texture {n}.png missing");
            var result = new Dictionary<string, Material>();
            foreach (var raw in File.ReadAllLines(root + "/Textures/materials.txt"))
            {
                var line = raw.Trim();
                if (line.Length == 0 || line.StartsWith("#")) continue;
                var p = line.Split('|');
                var name = p[0];
                if (p[1].StartsWith("SHARED:"))
                {
                    var sharedPath = $"{AssetPackEditorStore.SharedPacksBasePath}/shared/{p[1].Substring(7)}.mat".Replace('\\', '/');
                    result[name] = AssetDatabase.LoadAssetAtPath<Material>(sharedPath)
                                   ?? throw new Exception($"{name}: shared material {sharedPath} not found");
                    Debug.Log($"material {name} -> shared {sharedPath}");
                    continue;
                }
                var matPath = $"{matDir}/{name}.mat";
                var mat = AssetDatabase.LoadAssetAtPath<Material>(matPath);
                if (mat == null)
                {
                    mat = new Material(shader);
                    AssetDatabase.CreateAsset(mat, matPath);
                }
                mat.shader = shader;
                ColorUtility.TryParseHtmlString("#" + p[1], out var colour);
                mat.SetColor("_BaseColor", colour);
                mat.SetTexture("_MainTex", Tex(p.Length > 4 && p[4].Length > 0 ? p[4] : "white"));
                mat.SetTexture("_BumpMap", Tex(p.Length > 5 && p[5].Length > 0 ? p[5] : "flat_normal"));
                mat.SetTexture("_MetallicGlossMap", Tex(p[2]));
                mat.SetFloat("_Smoothness", float.Parse(p[3], CultureInfo.InvariantCulture));
                EditorUtility.SetDirty(mat);
                result[name] = mat;
                Debug.Log($"material {name}");
            }
            return result;
        }

        static void MakePrefabs(string root, Dictionary<string, Material> mats)
        {
            foreach (var guid in AssetDatabase.FindAssets("t:Model", new[] { root + "/Models" }))
            {
                var path = AssetDatabase.GUIDToAssetPath(guid);
                var mi = (ModelImporter)AssetImporter.GetAtPath(path);
                mi.animationType = ModelImporterAnimationType.None;
                mi.importAnimation = false;
                mi.bakeAxisConversion = false;
                mi.materialImportMode = ModelImporterMaterialImportMode.ImportStandard;
                foreach (var kv in mats)
                    mi.AddRemap(new AssetImporter.SourceAssetIdentifier(typeof(Material), kv.Key), kv.Value);
                mi.SaveAndReimport();

                var name = Path.GetFileNameWithoutExtension(path);
                var model = AssetDatabase.LoadAssetAtPath<GameObject>(path);
                var go = (GameObject)PrefabUtility.InstantiatePrefab(model);
                PrefabUtility.UnpackPrefabInstance(go, PrefabUnpackMode.Completely, InteractionMode.AutomatedAction);
                go.name = name;

                var bounds = new Bounds();
                var first = true;
                foreach (var r in go.GetComponentsInChildren<MeshRenderer>())
                {
                    foreach (var m in r.sharedMaterials)
                        if (m == null || !mats.ContainsValue(m))
                            Debug.LogWarning($"{name}/{r.name}: material not remapped ({(m ? m.name : "null")})");
                    if (first) { bounds = r.bounds; first = false; } else bounds.Encapsulate(r.bounds);
                }
                Debug.Log($"prefab {name}: bounds min {bounds.min} max {bounds.max}");

                var map = go.AddComponent<MaterialMap>();
                foreach (var kv in mats)
                    map.entries.Add(new MaterialMap.MapEntry { name = kv.Key, material = kv.Value });

                // the engine itself; the swappable parts (cab, stack, end equipment) are plain models
                if (File.Exists(Path.Combine(Path.GetDirectoryName(path), name + "-clips.json")))
                    SetUpPorter(root, name, go, path);
                else if (name.StartsWith("ir-minecar-axle-"))
                    SetUpMineCarAxle(root, name, go);
                else if (name.StartsWith("ir-minecar-"))
                    AddBodyCollider(name, go, bounds);

                PrefabUtility.SaveAsPrefabAsset(go, $"{root}/{name}.prefab");
                UnityEngine.Object.DestroyImmediate(go);
            }
        }

        /// Moving parts come as <part>__<material> objects with their origin on the pivot.
        /// Each part goes under a "<part>" transform at that pivot with identity rotation,
        /// and the clips (keyframes from blender/export.py, Blender space: x right, y forward,
        /// z up, angles about +x) key those transforms. Blender (x, y, z) is Unity (x, z, y),
        /// and an angle a about Blender +x is -a about Unity +x.
        static void SetUpPorter(string root, string name, GameObject go, string fbxPath)
        {
            var parts = new Dictionary<string, Transform>();
            foreach (var t in go.GetComponentsInChildren<Transform>(true).ToList())
            {
                var i = t.name.IndexOf("__", StringComparison.Ordinal);
                if (t == go.transform || i < 0) continue;
                var part = t.name.Substring(0, i);
                if (part == "body") continue;
                if (!parts.TryGetValue(part, out var pivot))
                {
                    pivot = new GameObject(part).transform;
                    pivot.SetParent(go.transform, false);
                    pivot.localPosition = go.transform.InverseTransformPoint(t.position);
                    pivot.localRotation = Quaternion.identity;
                    parts[part] = pivot;
                    Debug.Log($"porter {name}: pivot {part} at {pivot.localPosition}");
                }
                t.SetParent(pivot, true);
            }
            // 0-4-2: the truck wheels ride in the truck, which the game swings to the track
            // (the definition's wheelset transform "trailing"); both pivots sit on the axle
            if (parts.TryGetValue("trailing", out var truck) && parts.TryGetValue("trailingwheels", out var tw))
                tw.SetParent(truck, true);
            var trailing = parts.ContainsKey("trailing");
            var back = trailing ? 1.75f : 0f;                // porter.py EXT_042
            var cabShift = trailing ? 0.38f : 0f;            // porter.py CAB_SHIFT_042

            var col = new GameObject("Exterior Collider");
            col.transform.SetParent(go.transform, false);
            col.layer = CarLayer;
            // tank and boiler, cab, frames and beams (blender/porter.py: rail-head origin, smokebox toward +Z)
            var tank = col.AddComponent<BoxCollider>();
            tank.center = new Vector3(0f, 1.55f, 0.55f);
            tank.size = new Vector3(1.4f, 1.3f, 2.9f);
            var cab = col.AddComponent<BoxCollider>();
            cab.center = new Vector3(0f, 1.9f, -1.14f - cabShift);
            cab.size = new Vector3(1.9f, 1.8f, 1.75f);
            var frame = col.AddComponent<BoxCollider>();
            frame.center = new Vector3(0f, 0.6f, -back / 2f);
            frame.size = new Vector3(1.4f, 0.8f, 4.27f + back);
            if (back > 0f)
            {
                // the bunker (blender/porter_trailing.py)
                var bunker = col.AddComponent<BoxCollider>();
                bunker.center = new Vector3(0f, 1.38f, -3.33f);
                bunker.size = new Vector3(1.7f, 1.0f, 0.74f);
            }

            go.AddComponent<Animator>();
            var animMap = go.AddComponent<AnimationMap>();
            var json = File.ReadAllText(Path.Combine(Path.GetDirectoryName(fbxPath), name + "-clips.json"));
            foreach (var clipName in new[] { "Drivers", "Throttle", "Reverser", "Trailing", "Coal" })
            {
                if (!json.Contains($"\"{clipName}\"")) continue;
                var clip = BuildClip(root, name, go, parts, json, clipName);
                animMap.animationClips.Add(new AnimationMap.MapEntry { name = clipName, clip = clip });
            }
        }

        /// The mine car's one-axle "truck" (blender/export_minecar.py): the wheels__ objects go
        /// under a "wheels" transform on the axle centre (the definition's wheel transform; the
        /// game spins it about local X). A truck needs an AnimationMap with its brake clip;
        /// the car has no brake rigging, so "Brake" is an empty clip.
        static void SetUpMineCarAxle(string root, string name, GameObject go)
        {
            Transform wheels = null;
            foreach (var t in go.GetComponentsInChildren<Transform>(true).ToList())
            {
                if (!t.name.StartsWith("wheels__", StringComparison.Ordinal)) continue;
                if (wheels == null)
                {
                    wheels = new GameObject("wheels").transform;
                    wheels.SetParent(go.transform, false);
                    wheels.localPosition = go.transform.InverseTransformPoint(t.position);
                    wheels.localRotation = Quaternion.identity;
                    Debug.Log($"minecar {name}: wheels at {wheels.localPosition}");
                }
                t.SetParent(wheels, true);
            }
            if (wheels == null) throw new Exception($"{name}: no wheels__ objects");
            // no Animator: the game's PrepareTruckPrefab adds one to the AnimationMap's object
            // itself, and with one already there it gets null back and the truck fails to load
            var animMap = go.AddComponent<AnimationMap>();
            var clipPath = $"{root}/{name}-brake.anim";
            var clip = AssetDatabase.LoadAssetAtPath<AnimationClip>(clipPath);
            if (clip == null)
            {
                clip = new AnimationClip();
                AssetDatabase.CreateAsset(clip, clipPath);
            }
            clip.ClearCurves();
            // one still key on the wheels' own pose, so the clip has a length and moves nothing
            var p = wheels.localPosition;
            var tpath = AnimationUtility.CalculateTransformPath(wheels, go.transform);
            clip.SetCurve(tpath, typeof(Transform), "m_LocalPosition.y", AnimationCurve.Constant(0f, 1f, p.y));
            EditorUtility.SetDirty(clip);
            animMap.animationClips.Add(new AnimationMap.MapEntry { name = "Brake", clip = clip });
        }

        /// A plain freight car body: one box collider over its mesh, on the car layer.
        static void AddBodyCollider(string name, GameObject go, Bounds bounds)
        {
            var col = new GameObject("Exterior Collider");
            col.transform.SetParent(go.transform, false);
            col.layer = CarLayer;
            var box = col.AddComponent<BoxCollider>();
            box.center = go.transform.InverseTransformPoint(bounds.center);
            box.size = bounds.size;
            Debug.Log($"minecar {name}: collider {box.center} {box.size}");
        }

        static AnimationClip BuildClip(string root, string name, GameObject go, Dictionary<string, Transform> parts,
                                       string json, string clipName)
        {
            // tiny hand parser: {"<clip>": {"length": L, "parts": {"<part>": [[dx, dy, dz, a], ...], ...}}, ...}
            var c0 = json.IndexOf($"\"{clipName}\"", StringComparison.Ordinal);
            var p0 = json.IndexOf("\"parts\"", c0, StringComparison.Ordinal);
            var lenAt = json.IndexOf("\"length\"", c0, StringComparison.Ordinal);
            var length = float.Parse(json.Substring(lenAt + 9, json.IndexOf(',', lenAt) - lenAt - 9).Trim(),
                                     CultureInfo.InvariantCulture);
            var depth = 0;
            var i = json.IndexOf('{', p0);
            var start = i;
            for (; i < json.Length; i++)
            {
                if (json[i] == '{') depth++;
                else if (json[i] == '}' && --depth == 0) break;
            }
            var body = json.Substring(start + 1, i - start - 1);

            var clipPath = $"{root}/{name}-{clipName.ToLowerInvariant()}.anim";
            var clip = AssetDatabase.LoadAssetAtPath<AnimationClip>(clipPath);
            if (clip == null)
            {
                clip = new AnimationClip();
                AssetDatabase.CreateAsset(clip, clipPath);
            }
            clip.ClearCurves();
            clip.frameRate = 60f;
            var pos = 0;
            while (true)
            {
                var q0 = body.IndexOf('"', pos);
                if (q0 < 0) break;
                var q1 = body.IndexOf('"', q0 + 1);
                var part = body.Substring(q0 + 1, q1 - q0 - 1);
                var a0 = body.IndexOf('[', q1);
                var a1 = body.IndexOf("]]", a0, StringComparison.Ordinal);
                var rows = body.Substring(a0 + 2, a1 - a0 - 2).Split(new[] { "], [", "],[" }, StringSplitOptions.None)
                    .Select(r => r.Split(',').Select(v => float.Parse(v.Trim(), CultureInfo.InvariantCulture)).ToArray())
                    .ToArray();
                pos = a1 + 2;
                if (!parts.TryGetValue(part, out var pivot))
                    throw new Exception($"{name} {clipName}: no part {part}");
                var p = pivot.localPosition;
                var n = rows.Length;
                var keys = new Keyframe[7][];
                for (var k = 0; k < 7; k++) keys[k] = new Keyframe[n];
                for (var s = 0; s < n; s++)
                {
                    var t = length * s / (n - 1);
                    var r = rows[s];
                    var q = Quaternion.AngleAxis(-r[3] * Mathf.Rad2Deg, Vector3.right);
                    var v = new[] { p.x + r[0], p.y + r[2], p.z + r[1], q.x, q.y, q.z, q.w };
                    for (var k = 0; k < 7; k++) keys[k][s] = new Keyframe(t, v[k]);
                }
                var props = new[] { "m_LocalPosition.x", "m_LocalPosition.y", "m_LocalPosition.z",
                                    "m_LocalRotation.x", "m_LocalRotation.y", "m_LocalRotation.z", "m_LocalRotation.w" };
                var tpath = AnimationUtility.CalculateTransformPath(pivot, go.transform);
                for (var k = 0; k < 7; k++)
                {
                    var curve = new AnimationCurve(keys[k]);
                    for (var s = 0; s < n; s++)
                    {
                        // smooth tangents from the neighbouring samples (clamped at the ends)
                        var a = keys[k][Math.Max(s - 1, 0)];
                        var b = keys[k][Math.Min(s + 1, n - 1)];
                        var slope = (b.value - a.value) / Mathf.Max(b.time - a.time, 1e-6f);
                        var key = curve.keys[s];
                        key.inTangent = key.outTangent = slope;
                        curve.MoveKey(s, key);
                    }
                    clip.SetCurve(tpath, typeof(Transform), props[k], curve);
                }
            }
            EditorUtility.SetDirty(clip);
            Debug.Log($"clip {name} {clipName}: {clip.length:F2} s");
            return clip;
        }

        static void Build(string dir, string modDev)
        {
            AssetPackEditorPrefs.BuildPath = modDev;
            var window = typeof(AssetPackWorkspaceWindow);
            const BindingFlags f = BindingFlags.NonPublic | BindingFlags.Static;
            var sortedWith = window.GetMethod("SortedWithDependencies", f) ?? throw new Exception("SortedWithDependencies not found");
            var loadAdk = window.GetMethod("LoadAdkStores", f) ?? throw new Exception("LoadAdkStores not found");
            var sorted = (List<AssetPackEditorStore>)sortedWith.Invoke(null, new object[] { dir });
            if (!sorted.Any(s => s.DirectoryName == dir))
                throw new Exception($"{dir}: not found in the ADK or has dependency errors");
            var adk = (List<AssetPackEditorStore>)loadAdk.Invoke(null, null);
            AssetPackEditorStore.BuildBundles(modDev, sorted, adk, AssetPackEditorStore.ViolationSeverity.Warning);
        }
    }
}
