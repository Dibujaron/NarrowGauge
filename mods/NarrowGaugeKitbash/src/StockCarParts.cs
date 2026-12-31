using System;
using System.Collections.Generic;
using HarmonyLib;
using Model;
using UI;
using UnityEngine;
using UnityEngine.Rendering;

namespace NarrowGaugeKitbash
{
    /// Turns the 36 ft boxcar into a stock car (all gauges) when its model loads: the siding, the inner wall and the doors'
    /// panels come off and StockCarShape's boards go on. Roof, ends, floor, underframe and fittings stay. The stock colliders
    /// stay too, so the doors are clicked as on the boxcar.
    ///
    /// By SetupTrucks the car has its own copies of its materials (see OreGondolaParts), so the boards take its paint and wear.
    [HarmonyPatch(typeof(Car), "SetupTrucks")]
    internal static class StockCarParts
    {
        private const string StockCar = "dibujaron/sm-stockcar-36ft-n3";
        private const float InnerWall = 1.28f;  // the inner wall's faces lie at |x| 1.297..1.394, the ceiling's and ends' run across

        private static readonly AccessTools.FieldRef<Car, Renderer[]> BodyRenderers = AccessTools.FieldRefAccess<Car, Renderer[]>("_bodyRenderers");
        private static readonly Dictionary<string, Mesh> Stripped = new Dictionary<string, Mesh>();
        private static Mesh _sides, _leftDoor, _rightDoor;

        private static void Prefix(Car __instance)
        {
            try
            {
                string id = __instance.DefinitionInfo.Identifier ?? "";
                if (GaugeRegistration.ModelBase(id) != StockCar) return;
                Convert(__instance, id);
            }
            catch (Exception ex)
            {
                Loader.LogError($"Stock car sides failed: {ex}");
            }
        }

        private static void Convert(Car car, string id)
        {
            Transform body = car.BodyTransform;
            MeshFilter sides = null, left = null, right = null;
            var distant = new List<MeshFilter>();
            foreach (MeshFilter mf in body.GetComponentsInChildren<MeshFilter>(includeInactive: true))
                switch (mf.name)
                {
                    case "Sides": sides = mf; break;
                    case "Left Door": left = mf; break;
                    case "Right Door": right = mf; break;
                    case "Sides_LOD1": case "Left Door_LOD1": case "Right Door_LOD1": distant.Add(mf); break;
                }
            if (sides == null || left == null || right == null)
            {
                Loader.LogError($"{id}: boxcar's sides or doors not found, so it stays a boxcar");
                return;
            }
            Material[] mats = sides.GetComponent<MeshRenderer>().sharedMaterials;  // Body Colorable, Interior
            if (mats.Length != 2)
            {
                Loader.LogError($"{id}: boxcar's sides have {mats.Length} materials, expected 2, so it stays a boxcar");
                return;
            }

            // Everything that can fail comes before the first change to the car.
            Mesh bareSides = Strip(body, sides, (sub, a, b, c) => sub == 0 || (Outer(a) && Outer(b) && Outer(c)));
            Mesh bareLeft = Strip(body, left, (sub, a, b, c) => Panel(a) && Panel(b) && Panel(c));
            Mesh bareRight = Strip(body, right, (sub, a, b, c) => Panel(a) && Panel(b) && Panel(c));
            if (_sides == null)
            {
                _sides = Build(StockCarShape.Sides(), "NarrowGauge_StockCarSides");
                _leftDoor = Build(StockCarShape.Door(1f), "NarrowGauge_StockCarDoorL");
                _rightDoor = Build(StockCarShape.Door(-1f), "NarrowGauge_StockCarDoorR");
            }

            var added = new List<Renderer>(BodyRenderers(car));
            MeshRenderer like = sides.GetComponent<MeshRenderer>();
            added.Add(Hang(body, body, _sides, mats, like));
            added.Add(Hang(body, left.transform, _leftDoor, mats, like));
            added.Add(Hang(body, right.transform, _rightDoor, mats, like));
            sides.sharedMesh = bareSides;
            left.sharedMesh = bareLeft;
            right.sharedMesh = bareRight;
            // The far model's plain walls. The boards are outside the LOD group, like the stock roof and ends, and always drawn.
            foreach (MeshFilter mf in distant) mf.sharedMesh = null;
            // Car.SetVisible turns exactly these off when the car is far away.
            BodyRenderers(car) = added.ToArray();
        }

        private static bool Outer(Vector3 p) => Mathf.Abs(p.x) >= InnerWall;

        /// The door's grooved panel and its back, inside the rails and stiles.
        private static bool Panel(Vector3 p) => p.y > 1.2f && p.y < 3.58f && Mathf.Abs(p.z) < 0.965f && Mathf.Abs(p.x) < 1.4535f;

        /// Laid out in body space with the doors shut (as they are when the model has just loaded), then hung on parent.
        private static MeshRenderer Hang(Transform body, Transform parent, Mesh mesh, Material[] mats, MeshRenderer like)
        {
            var go = new GameObject(mesh.name) { layer = like.gameObject.layer };
            go.transform.SetParent(body, worldPositionStays: false);
            if (parent != body) go.transform.SetParent(parent, worldPositionStays: true);
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            var mr = go.AddComponent<MeshRenderer>();
            mr.sharedMaterials = mats;
            mr.shadowCastingMode = like.shadowCastingMode;
            mr.receiveShadows = like.receiveShadows;
            mr.renderingLayerMask = like.renderingLayerMask;
            mr.lightProbeUsage = like.lightProbeUsage;
            mr.reflectionProbeUsage = like.reflectionProbeUsage;
            return mr;
        }

        /// A copy of the mesh without the triangles `drop` picks (submesh, corners in body space).
        private static Mesh Strip(Transform body, MeshFilter mf, Func<int, Vector3, Vector3, Vector3, bool> drop)
        {
            if (Stripped.TryGetValue(mf.name, out Mesh done) && done != null) return done;
            Matrix4x4 toBody = WheelsetNarrower.BodyFromMesh(body, mf);
            RawMesh raw = RawMesh.Read(mf.sharedMesh);
            var pos = new Vector3[raw.VertexCount];
            for (int v = 0; v < pos.Length; v++) pos[v] = toBody.MultiplyPoint3x4(raw.GetPosition(v));
            List<int>[] tris = raw.GetSubMeshTriangles();
            int gone = 0, all = 0;
            for (int s = 0; s < tris.Length; s++)
            {
                if (tris[s] == null) continue;
                var keep = new List<int>(tris[s].Count);
                for (int i = 0; i + 2 < tris[s].Count; i += 3)
                {
                    int a = tris[s][i], b = tris[s][i + 1], c = tris[s][i + 2];
                    all++;
                    if (drop(s, pos[a], pos[b], pos[c])) { gone++; continue; }
                    keep.Add(a); keep.Add(b); keep.Add(c);
                }
                tris[s] = keep;
            }
            if (gone == 0) throw new InvalidOperationException($"{mf.name}: no siding found to take off");
            raw.SetSubMeshTriangles(tris);
            Mesh res = raw.ToMesh("NarrowGauge_Bare_" + mf.name);
            res.hideFlags = HideFlags.DontUnloadUnusedAsset;
            Loader.Log($"Stock car: {mf.name}, {gone} of {all} faces taken off");
            return Stripped[mf.name] = res;
        }

        private static Mesh Build(StockCarShape s, string name)
        {
            var mesh = new Mesh { name = name, indexFormat = IndexFormat.UInt16, hideFlags = HideFlags.DontUnloadUnusedAsset };
            mesh.SetVertices(s.Vertices);
            mesh.SetNormals(s.Normals);
            mesh.SetUVs(0, s.Uvs);
            mesh.subMeshCount = s.Triangles.Length;
            for (int i = 0; i < s.Triangles.Length; i++) mesh.SetTriangles(s.Triangles[i], i);
            mesh.RecalculateBounds();
            mesh.RecalculateTangents();
            return mesh;
        }
    }

    /// The base game has no stock car, so its lists need the car type "S" (AAR: SM and the like): a name and place in the placer
    /// and equipment window, and that it is freight. The game wipes both lists every time a world loads.
    [HarmonyPatch(typeof(UI.Menu.GlobalGameManager), "ClearModRegistries")]
    internal static class StockCarType
    {
        internal static void Register()
        {
            CarTypeDisplayRegistry.Register("S", "Stock Car", 65);
            if (!CarType.FreightCarTypePrefixes.Contains("S")) CarType.FreightCarTypePrefixes.Add("S");
        }

        private static void Postfix() => Register();
    }
}
