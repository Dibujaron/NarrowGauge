// Headless build for the Western Structures pack. Copied by tools/build.sh into the ADK at
// Assets/Scripts/AssetPack/Editor/ so it compiles into AssetPack.Editor.
//
// Unity.exe -batchmode -quit -projectPath <adk> -executeMethod AssetPack.Editor.HeadlessBuild.Run
//           -packDir WesternStructures -modDev <Documents/Railroader/ModDev>
//
// Steps: texture import settings -> materials on the shared Environment shader -> FBX material
// remap -> one prefab per model at the pack root -> the ADK's own BuildBundles into ModDev.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using UnityEditor;
using UnityEngine;

namespace AssetPack.Editor
{
    public static class HeadlessBuild
    {
        const string EnvShader = "Assets/SharedPacks/shared/Shader/Standard Environment Metallic (Shared).shadergraph";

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
                var normal = path.EndsWith("_normal.png");
                var mgs = path.EndsWith("_mgs.png");
                ti.textureType = normal ? TextureImporterType.NormalMap : TextureImporterType.Default;
                ti.sRGBTexture = !(normal || mgs);
                ti.alphaSource = mgs ? TextureImporterAlphaSource.FromInput : TextureImporterAlphaSource.None;
                ti.alphaIsTransparency = false;
                ti.mipmapEnabled = true;
                ti.wrapMode = TextureWrapMode.Repeat;
                ti.SaveAndReimport();
            }
        }

        static Dictionary<string, Material> MakeMaterials(string root)
        {
            var shader = AssetDatabase.LoadAssetAtPath<Shader>(EnvShader)
                         ?? throw new Exception("shared Environment shader not found at " + EnvShader);
            var matDir = root + "/Materials";
            if (!AssetDatabase.IsValidFolder(matDir))
                AssetDatabase.CreateFolder(root, "Materials");
            var result = new Dictionary<string, Material>();
            // materials.txt: "<material> <albedo|SHARED:path> <normal> <mgs> <wear> <tint strength> <tint colour>" (texture names without .png)
            foreach (var line in File.ReadAllLines(root + "/Textures/materials.txt"))
            {
                var p = line.Split(new[] { ' ' }, StringSplitOptions.RemoveEmptyEntries);
                if (p.Length != 7) continue;
                var name = p[0];
                if (p[1].StartsWith("SHARED:"))
                {
                    var sharedPath = $"{AssetPackEditorStore.SharedPacksBasePath}/shared/{p[1].Substring(7).Replace("%20", " ")}.mat"
                        .Replace('\\', '/');
                    result[name] = AssetDatabase.LoadAssetAtPath<Material>(sharedPath)
                                   ?? throw new Exception($"{name}: shared material {sharedPath} not found");
                    Debug.Log($"material {name} -> shared {sharedPath}");
                    continue;
                }
                Texture2D Tex(string n) => AssetDatabase.LoadAssetAtPath<Texture2D>($"{root}/Textures/{n}.png")
                                           ?? throw new Exception($"{name}: texture {n}.png missing");
                var matPath = $"{matDir}/{name}.mat";
                var mat = AssetDatabase.LoadAssetAtPath<Material>(matPath);
                if (mat == null)
                {
                    mat = new Material(shader);
                    AssetDatabase.CreateAsset(mat, matPath);
                }
                mat.shader = shader;
                mat.SetTexture("_MainTex", Tex(p[1]));
                mat.SetTexture("_BumpMap", Tex(p[2]));
                mat.SetTexture("_MetallicGlossMap", Tex(p[3]));
                mat.SetFloat("_Wear", float.Parse(p[4], System.Globalization.CultureInfo.InvariantCulture));
                // grime where the models' second UV says (blender/grime.py): V 0 none, 0.5 full, straight in between
                mat.SetFloat("_UV1DiffuseInfluence", float.Parse(p[5], System.Globalization.CultureInfo.InvariantCulture));
                mat.SetFloat("_UV1Sharpness", 2f / 3f);
                if (!ColorUtility.TryParseHtmlString("#" + p[6], out var tint)) throw new Exception($"{name}: bad colour {p[6]}");
                mat.SetColor("_UV1DiffuseColor", tint);
                EditorUtility.SetDirty(mat);
                result[name] = mat;
                Debug.Log($"material {name}");
            }
            // materials no model uses any more: generated here, and the pack bundles its whole folder
            foreach (var guid in AssetDatabase.FindAssets("t:Material", new[] { matDir }))
            {
                var path = AssetDatabase.GUIDToAssetPath(guid);
                if (!result.ContainsKey(Path.GetFileNameWithoutExtension(path))) AssetDatabase.DeleteAsset(path);
            }
            return result;
        }

        static void MakePrefabs(string root, Dictionary<string, Material> mats)
        {
            foreach (var guid in AssetDatabase.FindAssets("t:Model", new[] { root + "/Models" }))
            {
                var path = AssetDatabase.GUIDToAssetPath(guid);
                var mi = (ModelImporter)AssetImporter.GetAtPath(path);
                mi.animationType = ModelImporterAnimationType.Generic;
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
                PrefabUtility.SaveAsPrefabAsset(go, $"{root}/{name}.prefab");
                UnityEngine.Object.DestroyImmediate(go);
            }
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
