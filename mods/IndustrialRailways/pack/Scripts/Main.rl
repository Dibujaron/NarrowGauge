from railroader import ui
import "rr/UIExtensions" as uiExt

// Customize panel for the Porter-type 0-4-0ST and 0-4-2ST: the catalogue's options (stack, cab,
// end equipment) and the paint. Each option is a car property; the definition's
// EnableComponentsPropertyEquals scripts show the matching part model.

var porters = ["dibujaron/ir-porter", "dibujaron/ir-porter-3ft", "dibujaron/ir-porter-2ft",
              "dibujaron/ir-porter-metre", "dibujaron/ir-porter-cape", "dibujaron/ir-porter-800mm",
              "dibujaron/ir-porter-2ft6in", "dibujaron/ir-porter-2ft3in", "dibujaron/ir-porter-600mm",
              "dibujaron/ir-porter042", "dibujaron/ir-porter042-3ft", "dibujaron/ir-porter042-2ft",
              "dibujaron/ir-porter042-metre", "dibujaron/ir-porter042-cape",
              "dibujaron/ir-porter042-800mm", "dibujaron/ir-porter042-2ft6in",
              "dibujaron/ir-porter042-2ft3in", "dibujaron/ir-porter042-600mm"]

// the four-wheel mine car: paint only (each new car gets one of its wood schemes at random)
var minecars = ["dibujaron/ir-minecar", "dibujaron/ir-minecar-3ft", "dibujaron/ir-minecar-2ft",
               "dibujaron/ir-minecar-metre", "dibujaron/ir-minecar-cape", "dibujaron/ir-minecar-800mm",
               "dibujaron/ir-minecar-2ft6in", "dibujaron/ir-minecar-2ft3in", "dibujaron/ir-minecar-600mm"]

var paint = [
    ["Renderer.body", "Body"],
    ["Renderer.smokebox", "Smokebox"],
    ["Renderer.cab.wood", "Cab Wood"],
    ["Renderer.cab.steel", "Cab Steel"],
    ["Renderer.cab.trim", "Cab Trim"],
    ["Renderer.roof", "Roof"],
    ["Renderer.beam", "Beams and Steps"],
    ["Renderer.pilot", "Pilot"],
    ["Renderer.drivers", "Drivers"],
    ["Renderer.headlight", "Headlight Cases"],
    ["Renderer.brass", "Brass"],
    ["Renderer.interior", "Interior"]
]

func onWorldLoad(ctx) {
    for carId in minecars {
        ui.registerStyleProperty(carId, "Renderer.minecar.wood", "color", "Boards", "paint")
        ui.registerStyleProperty(carId, "Renderer.minecar.iron", "color", "Ironwork", "paint")
        ui.registerStyleProperty(carId, "Decal.lettering", "color", "Lettering", "color")
    }
    for carId in porters {
        ui.extend("carInspector.equipment.customize")
            .id(carId + "-configurations")
            .matching({"identifier": carId})
            .priority(100)
            .with(buildPorterUI)
        for p in paint {
            ui.registerStyleProperty(carId, p[0], "color", p[1], "paint")
        }
        ui.registerStyleProperty(carId, "Decal.lettering", "color", "Lettering", "color")
    }
}

func buildPorterUI(builder, car) {
    builder.section("Configurations", (b) => {
        uiExt.fieldPropertyDropdown(b, car.properties, "Smokestack", "customize.smokestack", [
            ["Straight (No. 2)", "straight"],
            ["Taper (No. 1)", "taper"],
            ["Diamond (No. 3)", "diamond"],
            ["Balloon (No. 4)", "balloon"],
            ["Sunflower (No. 5)", "sunflower"]
        ])
        uiExt.fieldPropertyDropdown(b, car.properties, "Cab", "customize.cab", [
            ["Wood", "wood"],
            ["Steel", "steel"]
        ])
        uiExt.fieldPropertyDropdown(b, car.properties, "Front End", "customize.front", [
            ["Step Boards", "steps"],
            ["Footboard and Hand-rail", "footboard"],
            ["Wooden Pilot", "woodpilot"],
            ["Iron Pilot", "ironpilot"]
        ])
        uiExt.fieldPropertyDropdown(b, car.properties, "Rear End", "customize.rear", [
            ["Step Boards", "steps"],
            ["Footboard and Hand-rail", "footboard"]
        ])
    })
}
