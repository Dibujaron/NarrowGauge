using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using System.Reflection.Emit;
using AssetPack.Runtime;
using Game.Scripting.Modding;
using HarmonyLib;
using Model.Database;

namespace NarrowGaugeKitbash
{
    /// <summary>
    /// Runs this pack's Data.rl in the map editor too, so the kitbash locos and cars can be placed there.
    ///
    /// On entering the editor the game turns off every pack's data script (GlobalGameManager.EnterEditorPackMode ->
    /// AssetPackManager.SetDataScriptsEnabled(false)), because a data script can also rewrite Map.json (modifyMap),
    /// and the editor would save that into the map being edited. Our Data.rl only defines cars (modifyDefinitions),
    /// and modifyMap is gated on its own by AssetPackManager.DataScriptsLoaded, which this leaves alone. So in
    /// LoadDefinitions the check
    ///     if (_dataScriptsEnabled) DataScriptManager.ExecuteDataScriptForStore(store, ...)
    /// becomes
    ///     if (Allow(_dataScriptsEnabled, store)) ...
    /// and passes for this pack only. Other packs' data scripts stay off in the editor.
    /// </summary>
    [HarmonyPatch(typeof(AssetPackManager), "LoadDefinitions")]
    internal static class EditorDataScript
    {
        private static IEnumerable<CodeInstruction> Transpiler(IEnumerable<CodeInstruction> instructions)
        {
            List<CodeInstruction> code = instructions.ToList();
            FieldInfo enabled = AccessTools.Field(typeof(AssetPackManager), "_dataScriptsEnabled");
            MethodInfo execute = AccessTools.Method(typeof(DataScriptManager), nameof(DataScriptManager.ExecuteDataScriptForStore));

            int flag = code.FindIndex(c => c.LoadsField(enabled));
            int call = code.FindIndex(c => c.Calls(execute));
            // The store is the call's first argument: ldloc store; ldloc defs; ldloc mods; ldarg.0; call.
            CodeInstruction storeLoad = call >= 4 ? code[call - 4] : null;
            if (flag < 0 || call < flag || storeLoad == null || !storeLoad.IsLdloc())
            {
                Loader.LogError("EditorDataScript: LoadDefinitions doesn't match; kitbash cars won't be defined in the map editor");
                return code;
            }

            code.InsertRange(flag + 1, new[]
            {
                new CodeInstruction(storeLoad.opcode, storeLoad.operand),
                new CodeInstruction(OpCodes.Call, AccessTools.Method(typeof(EditorDataScript), nameof(Allow))),
            });
            return code;
        }

        private static bool Allow(bool enabled, AssetPackRuntimeStore store)
        {
            if (enabled) return true;
            try
            {
                return store != null && store.Identifier == Loader.Context?.ModIdentifier;
            }
            catch (Exception)
            {
                return false;
            }
        }
    }
}
