from railroader import ui
import "rr/UIExtensions" as uiExt

// The Frame setting. Engines that offer it are listed here and in src/FrameChoice.cs, which reloads the model.
func onWorldLoad(ctx) {
    for id in [
        "dibujaron/ls-440-an17", "dibujaron/ls-440-an17-3ft6in", "dibujaron/ls-440-an17-metre",
        "dibujaron/ls-260-gn24", "dibujaron/ls-260-gn24-3ft6in", "dibujaron/ls-260-gn24-metre",
        "dibujaron/ls-282-kn35", "dibujaron/ls-282-kn35-3ft6in", "dibujaron/ls-282-kn35-metre",
        "dibujaron/ls-280-cn25", "dibujaron/ls-280-cn25-3ft6in", "dibujaron/ls-280-cn25-metre"
    ] {
        ui.extend("carInspector.equipment.customize")
            .id("narrow-gauge-frame-" + id)
            .matching({ "identifier": id })
            .priority(90)
            .with(buildFrameUI)
    }
}

func buildFrameUI(builder, car) {
    builder.section("Narrow Gauge", (b) => {
        uiExt.fieldPropertyDropdown(b, car.properties, "Frame", "customize.narrowGaugeFrame", [
            ["Outside", null],
            ["Inside", "Inside"]
        ])
    })
}
