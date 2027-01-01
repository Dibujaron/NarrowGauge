from railroader import ui
import "rr/UIExtensions" as uiExt

// The Cn-25 and Kn-35 don't offer it in releases (src/Unreleased.cs): true shows it there, which also needs that build.
var ShowHeldBack = false

// The first one is the default.
var OutsideFirst = [["Outside", null], ["Inside", "Inside"]]
var InsideFirst = [["Inside", null], ["Outside", "Outside"]]

// The Frame setting. Engines that offer it are listed here and in src/FrameChoice.cs, which reloads the model.
func onWorldLoad(ctx) {
    frameSetting([
        "dibujaron/ls-440-an17", "dibujaron/ls-440-an17-3ft6in", "dibujaron/ls-440-an17-metre",
        "dibujaron/ls-260-gn24", "dibujaron/ls-260-gn24-3ft6in", "dibujaron/ls-260-gn24-metre"
    ], OutsideFirst)
    // The Cn-28 has inside frames unless set otherwise.
    frameSetting([
        "dibujaron/ls-280-cn28", "dibujaron/ls-280-cn28-3ft6in", "dibujaron/ls-280-cn28-metre"
    ], InsideFirst)
    if !ShowHeldBack { return }
    frameSetting([
        "dibujaron/ls-280-cn25", "dibujaron/ls-280-cn25-3ft6in", "dibujaron/ls-280-cn25-metre",
        "dibujaron/ls-282-kn35", "dibujaron/ls-282-kn35-3ft6in", "dibujaron/ls-282-kn35-metre"
    ], OutsideFirst)
}

func frameSetting(ids, choices) {
    for id in ids {
        ui.extend("carInspector.equipment.customize")
            .id("narrow-gauge-frame-" + id)
            .matching({ "identifier": id })
            .priority(90)
            .with((builder, car) => buildFrameUI(builder, car, choices))
    }
}

func buildFrameUI(builder, car, choices) {
    builder.section("Narrow Gauge", (b) => {
        uiExt.fieldPropertyDropdown(b, car.properties, "Frame", "customize.narrowGaugeFrame", choices)
    })
}
