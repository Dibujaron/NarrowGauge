using UnityEngine;

namespace NarrowGaugeKitbash
{
    /// Per-side crank data (side index 0 = left / -x, 1 = right / +x). Angles are about the X axis,
    /// measured from +Y towards +Z, in axle space.
    internal sealed class CrankSide
    {
        public bool HasPin;
        public Vector2 PinCentre;        // (y, z)
        public Vector3 PinLocal;         // pin centre in the wheelset mesh's local coordinates
        public float PinBossRadius = 0.08f;
        public bool HasCounterweight;    // false: the builder generates one
        public float CwInnerR, CwOuterR; // crescent radii
        public float CwAngle;            // direction of the crescent's centroid, degrees
        public float CwHalfAngle = 50f;  // half its angular span, degrees
        public System.Collections.Generic.List<Vector3> CwTriangles = new System.Collections.Generic.List<Vector3>(); // the stock casting where it ends up, three corners a face, axle space
        public float CrankOuter;         // |x| of the crank's outer face
    }

    internal sealed class NarrowResult
    {
        public Mesh Mesh;
        public System.Collections.Generic.Dictionary<Mesh, Mesh> Parts = new System.Collections.Generic.Dictionary<Mesh, Mesh>(); // companion meshes, narrowed
        // All |x|, radii and pin positions below are in axle space: body axes, origin on the axle.
        public Vector3 AxleLocal;          // axle centre in the wheelset mesh's local coordinates
        public Matrix4x4 MeshFromAxle;     // axle space -> mesh local, as measured (generated parts use this)
        public float TyreInner, SlabOuter; // wheel slab |x| before narrowing
        public float NewOuterFace;         // |x| of the moved wheel's outer face
        public float WheelReach;           // |x| of the furthest part that moved in with the wheel: hubs and spokes can stand proud of the tyre
        public float OutboardLimit;        // |x| where the outboard parts (counterweight, crank pin) begin
        public float RMax;                 // wheel radius
        public CrankSide[] Sides = { new CrankSide(), new CrankSide() };
        public Vector2 PaintUV, SteelUV;
        public int PaintSub, SteelSub;
    }
}
