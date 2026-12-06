using UnityEngine;

namespace WheelNarrowing
{
    internal sealed class NarrowResult
    {
        public Mesh Mesh;
        // All |x|, radii and pin positions below are in axle space: body axes, origin on the axle.
        public Vector3 AxleLocal;
        public float TyreInner, SlabOuter; // wheel slab |x| before narrowing    // axle centre in the wheelset mesh's local coordinates
        public float NewOuterFace;   // |x| of the moved wheel's outer face
        public float OutboardLimit;  // |x| where the outboard parts (counterweight, crank pin) begin
        public float RMax;           // wheel radius
        public float CrankRadius;    // crank web radius (covers the crank pin)
        public Vector2 PinCentre;    // crank pin centre in (y, z), wheel-local
        public float PinBossRadius;
        public float CounterweightInnerR; // inner radius of the counterweight crescent
        public float CounterweightOuter; // |x| of the counterweight's outer face: the crank's outer plane
        public Vector2 PaintUV, SteelUV;
        public int PaintSub, SteelSub;
    }
}
