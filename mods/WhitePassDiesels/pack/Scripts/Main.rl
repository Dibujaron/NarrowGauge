from railroader import ui
import "rr/UIExtensions" as uiExt

// Paint and configuration controls for the White Pass diesels (Customize panel).
// The bodies are paint maps: Primary/Secondary/Tertiary/Extra are the four zones
// of whichever scheme is picked (see the CarStyle definitions).

var shovelnoses = ["dibujaron/wpy-shovelnose", "dibujaron/wpy-shovelnose-3ft", "dibujaron/wpy-shovelnose-3ft6in", "dibujaron/wpy-shovelnose-metre"]
var dl535es = ["dibujaron/wpy-dl535e", "dibujaron/wpy-dl535e-3ft", "dibujaron/wpy-dl535e-3ft6in", "dibujaron/wpy-dl535e-metre"]

func registerPaint(carId) {
    ui.registerStyleProperty(carId, "Renderer.body", "color1", "Primary", "paint")
    ui.registerStyleProperty(carId, "Renderer.body", "color2", "Secondary", "paint")
    ui.registerStyleProperty(carId, "Renderer.body", "color3", "Tertiary", "paint")
    ui.registerStyleProperty(carId, "Renderer.body", "color", "Roof", "paint")
    ui.registerStyleProperty(carId, "Renderer.pilot", "color", "Plow / Pilot", "paint")
    ui.registerStyleProperty(carId, "Renderer.grilles", "color", "Grilles", "paint")
    ui.registerStyleProperty(carId, "Renderer.handrails", "color", "Handrails", "paint")
    ui.registerStyleProperty(carId, "Renderer.exhausts", "color", "Stack", "paint")
    ui.registerStyleProperty(carId, "Renderer.underframe", "color", "Underframe", "paint")
    ui.registerStyleProperty(carId, "Renderer.truck", "color", "Trucks", "paint")
    ui.registerStyleProperty(carId, "Renderer.cabInterior", "color", "Cab Interior", "paint")
    ui.registerStyleProperty(carId, "Decal.roadNumber", "color", "Numbers", "color")
    ui.registerStyleProperty(carId, "Decal.railroadName", "color", "Lettering", "color")
}

func onWorldLoad(ctx) {
    for carId in shovelnoses {
        ui.extend("carInspector.equipment.customize")
            .id(carId + "-configurations")
            .matching({"identifier": carId})
            .priority(100)
            .with(buildShovelnoseUI)
        registerPaint(carId)
    }
    for carId in dl535es {
        ui.extend("carInspector.equipment.customize")
            .id(carId + "-configurations")
            .matching({"identifier": carId})
            .priority(100)
            .with(buildDl535eUI)
        registerPaint(carId)
        ui.registerStyleProperty(carId, "Renderer.topside", "color", "Roof Equipment", "paint")
    }
}

func buildShovelnoseUI(builder, car) {
    builder.section("Configurations", (b) => {
        uiExt.fieldPropertyDropdown(b, car.properties, "Front End", "customize.front", [
            ["Snow Plow", "plow"],
            ["Pilot", "pilot"]
        ])
        uiExt.fieldPropertyDropdown(b, car.properties, "Stack", "customize.stack", [
            ["Short", "short"],
            ["Alco (tall)", "tall"]
        ])
        uiExt.fieldPropertyDropdown(b, car.properties, "Weathering", "customize.weathering", [
            ["Clean", "clean"],
            ["Weathered", "weathered"]
        ])
    })
}

func buildDl535eUI(builder, car) {
    builder.section("Configurations", (b) => {
        uiExt.fieldPropertyDropdown(b, car.properties, "Front End", "customize.front", [
            ["Snow Plow", "plow"],
            ["Pilot", "pilot"]
        ])
        uiExt.fieldPropertyDropdown(b, car.properties, "Weathering", "customize.weathering", [
            ["Clean", "clean"],
            ["Weathered", "weathered"]
        ])
    })
}
