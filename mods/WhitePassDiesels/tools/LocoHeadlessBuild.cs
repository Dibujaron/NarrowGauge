// Headless build for the White Pass Diesels pack. Copied by tools/build.sh into the ADK at
// Assets/Scripts/AssetPack/Editor/ so it compiles into AssetPack.Editor.
//
// Unity.exe -batchmode -quit -projectPath <adk> -executeMethod AssetPack.Editor.LocoHeadlessBuild.Run
//           -packDir WhitePassDiesels -modDev <Documents/Railroader/ModDev>
//
// Steps: texture import settings -> car materials (shared car shader; the game swaps in its
// paint-map capable shader at load) -> FBX material remap -> one prefab per model with a
// MaterialMap (RendererGroup components look materials up by name) and colliders -> BuildBundles.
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
    public static class LocoHeadlessBuild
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
                ImportTextures(root + "/PaintMaps");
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

                // RendererGroup / DetailModel components resolve materials by name through this
                var map = go.AddComponent<MaterialMap>();
                foreach (var kv in mats)
                    map.entries.Add(new MaterialMap.MapEntry { name = kv.Key, material = kv.Value });

                if (name == "wpy-shovelnose")
                {
                    var col = new GameObject("Exterior Collider");
                    col.transform.SetParent(go.transform, false);
                    col.layer = CarLayer;
                    // carbody (rail-head origin, nose toward +Z)
                    var body = col.AddComponent<BoxCollider>();
                    body.center = new Vector3(0f, 2.44f, -0.03f);
                    body.size = new Vector3(2.9f, 2.68f, 13.05f);
                    var housing = col.AddComponent<BoxCollider>();
                    housing.center = new Vector3(0f, 4.05f, -4.18f);
                    housing.size = new Vector3(2.2f, 0.6f, 2.5f);
                    var frame = col.AddComponent<BoxCollider>();
                    frame.center = new Vector3(0f, 0.75f, 0f);
                    frame.size = new Vector3(2.2f, 0.7f, 13.2f);
                }

                if (name == "wpy-dl535e")
                {
                    var col = new GameObject("Exterior Collider");
                    col.transform.SetParent(go.transform, false);
                    col.layer = CarLayer;
                    // cab, narrower long hood (blender/dl535e.py: rail-head origin, short hood toward +Z)
                    var hood = col.AddComponent<BoxCollider>();
                    hood.center = new Vector3(0f, 2.66f, -1.9f);
                    hood.size = new Vector3(2.26f, 2.4f, 8.6f);
                    var cab = col.AddComponent<BoxCollider>();
                    cab.center = new Vector3(0f, 2.66f, 3.57f);
                    cab.size = new Vector3(2.92f, 2.4f, 2.5f);
                    var shortHood = col.AddComponent<BoxCollider>();
                    shortHood.center = new Vector3(0f, 2.22f, 5.48f);
                    shortHood.size = new Vector3(1.9f, 1.56f, 1.55f);
                    var frame = col.AddComponent<BoxCollider>();
                    frame.center = new Vector3(0f, 1.0f, 0f);
                    frame.size = new Vector3(3.1f, 0.9f, 13.4f);
                }

                var clips = Path.Combine(Path.GetDirectoryName(path), name + "-clips.txt");
                if (File.Exists(clips))
                    SetUpCab(root, name, go, File.ReadAllLines(clips));

                if (name.StartsWith("wpy-ge-truck") || name.StartsWith("wpy-alco-truck"))
                    SetUpTruck(root, name, go);

                PrefabUtility.SaveAsPrefabAsset(go, $"{root}/{name}.prefab");
                UnityEngine.Object.DestroyImmediate(go);
            }
        }

        /// Cab levers (blender/cab.py) come as <part>__<material> objects with their origin on the
        /// pivot. Each goes under a "<part>" transform there with identity rotation, and gets a clip
        /// "<part>" turning it over its travel. The Animator and AnimationMap also serve the Bell
        /// component, whose builder fails without them. Lines: part|axis (x, z = up)|degrees|toggle
        static void SetUpCab(string root, string name, GameObject go, string[] lines)
        {
            go.AddComponent<Animator>();
            var map = go.AddComponent<AnimationMap>();
            foreach (var line in lines.Where(l => l.Trim().Length > 0))
            {
                var f = line.Split('|');
                var part = f[0];
                var meshes = go.GetComponentsInChildren<Transform>(true).Where(t => t.name.StartsWith(part + "__")).ToList();
                if (meshes.Count == 0) throw new Exception($"{name}: no {part}__ objects");
                var pivot = new GameObject(part).transform;
                pivot.SetParent(go.transform, false);
                pivot.localPosition = go.transform.InverseTransformPoint(meshes[0].position);
                pivot.localRotation = Quaternion.identity;
                foreach (var t in meshes) t.SetParent(pivot, true);

                var axis = f[1] == "x" ? Vector3.right : Vector3.up;
                var degrees = float.Parse(f[2], CultureInfo.InvariantCulture);
                var clipPath = $"{root}/{name}-{part}.anim";
                var clip = AssetDatabase.LoadAssetAtPath<AnimationClip>(clipPath);
                if (clip == null)
                {
                    clip = new AnimationClip();
                    AssetDatabase.CreateAsset(clip, clipPath);
                }
                clip.ClearCurves();
                clip.frameRate = 60f;
                const int n = 11;
                var props = new[] { "x", "y", "z", "w" };
                for (var k = 0; k < 4; k++)
                {
                    var keys = new Keyframe[n];
                    for (var i = 0; i < n; i++)
                        keys[i] = new Keyframe(i / (n - 1f), Quaternion.AngleAxis(degrees * i / (n - 1f), axis)[k]);
                    var curve = new AnimationCurve(keys);
                    for (var i = 0; i < n; i++) curve.SmoothTangents(i, 0f);
                    clip.SetCurve(part, typeof(Transform), "m_LocalRotation." + props[k], curve);
                }
                EditorUtility.SetDirty(clip);
                map.animationClips.Add(new AnimationMap.MapEntry { name = part, clip = clip });

                if (f[3] == "1")
                {
                    // clicked, not dragged: the ToggleAnimation component looks for a collider here
                    pivot.gameObject.layer = CarLayer;       // 8, Clickable
                    var b = meshes[0].GetComponent<MeshRenderer>().bounds;
                    foreach (var t in meshes) b.Encapsulate(t.GetComponent<MeshRenderer>().bounds);
                    var box = pivot.gameObject.AddComponent<BoxCollider>();
                    box.center = pivot.InverseTransformPoint(b.center);
                    box.size = b.size + Vector3.one * 0.03f;
                }
                Debug.Log($"cab {name}: {part} at {pivot.localPosition}, clip {clip.length:F2} s");
            }
        }

        /// A truck model for a TruckDefinition: each wheelset{i}_* mesh goes under a
        /// "Wheelset{i}" transform at its axle with identity rotation (the game sets
        /// its localEulerAngles to (spin, 0, 0), so X must be the axle), and an
        /// AnimationMap carries the brake clip the definition names.
        static void SetUpTruck(string root, string name, GameObject go)
        {
            var parts = go.GetComponentsInChildren<Transform>(true)
                .Where(t => t != go.transform && t.name.StartsWith("wheelset")).ToList();
            foreach (var g in parts.GroupBy(t => t.name.Substring(0, t.name.IndexOf('_'))))
            {
                var ws = new GameObject("W" + g.Key.Substring(1));
                ws.transform.SetParent(go.transform, false);
                var first = g.First();
                var p = go.transform.InverseTransformPoint(first.position);
                ws.transform.localPosition = p;
                ws.transform.localRotation = Quaternion.identity;
                foreach (var t in g)
                    t.SetParent(ws.transform, true);
                Debug.Log($"truck {name}: {ws.name} at {p}");
            }
            // brake clip: shoes held where they are (a real curve, so the clip has length)
            var clipPath = $"{root}/{name}-brakes.anim";
            var clip = AssetDatabase.LoadAssetAtPath<AnimationClip>(clipPath);
            if (clip == null)
            {
                clip = new AnimationClip();
                AssetDatabase.CreateAsset(clip, clipPath);
            }
            clip.ClearCurves();
            var shoes = go.GetComponentsInChildren<Transform>(true).First(t => t.name.StartsWith("truck_shoe"));
            clip.SetCurve(AnimationUtility.CalculateTransformPath(shoes, go.transform), typeof(Transform),
                "m_LocalScale.x", AnimationCurve.Linear(0f, 1f, 0.5f, 1f));
            EditorUtility.SetDirty(clip);
            var map = go.AddComponent<AnimationMap>();
            map.animationClips.Add(new AnimationMap.MapEntry { name = "Brakes", clip = clip });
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
