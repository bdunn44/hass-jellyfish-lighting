# <img src=".github/images/jellyfish-icon.png" alt="JellyFish Lighting icon" height="50px"> JellyFish Lighting for Home Assistant

[![GitHub Release][releases-badge]][releases]
[![GitHub Activity][commits-badge]][commits]
![downloads][downloads-badge]
[![License][license-badge]](LICENSE)
[![hacs][hacsbadge]][hacs]
[![Community Forum][forum-badge]][forum]
[![BuyMeCoffee][buymecoffee-badge]][buymecoffee]

This component is designed to integrate with [JellyFish Lighting][jellyfish-lighting] installations. It currently supports turning lights on & off, setting solid colors with brightness control, and playing patterns saved on the controller (including Music Box patterns) or captured from the JellyFish app's library. If your installation includes more than one zone you can control each zone individually.

<img src=".github/images/combined.png" alt="A JellyFish zone in Home Assistant: brightness control, the pattern list, and the color picker" width="800"/>

Your controller appears as a device with one light per zone:

<img src=".github/images/device.png" alt="The JellyFish controller's device page in Home Assistant, showing its firmware version and a light for each zone" width="560"/>

This is an unofficial integration that has not been developed or endorsed by JellyFish Lighting.

## Installation (the easy way)

If you've already installed HACS (https://hacs.xyz/), simply click this button!

[![Open your Home Assistant instance and open the hass-jellyfish-lighting repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=bdunn44&repository=hass-jellyfish-lighting&category=integration)

## Installation (via HACS)

1. Install HACS in your Home Assisstant installation (see https://hacs.xyz/ for detailed instructions)
1. Navigate to HACS within your Home Assistant instance (Menu > HACS)
1. Select "Integrations"
1. Search for the "JellyFish Lighting" integration, open it, and click "Download"
1. Restart Home Assistant
1. In the HA UI go to "Configuration" -> "Integrations" click "+" and search for "JellyFish Lighting"
1. Enter the host/IP of your JellyFish Controller.

_**Note:** it is highly recommended to set a static IP for your controller if you haven't already!_

## Manual Installation

1. Using the tool of choice open the directory (folder) for your HA configuration (where you find `configuration.yaml`).
1. If you do not have a `custom_components` directory (folder) there, you need to create it.
1. In the `custom_components` directory (folder) create a new folder called `jellyfish_lighting`.
1. Download _all_ the files from the `custom_components/jellyfish_lighting/` directory (folder) in this repository.
1. Place the files you downloaded in the new directory (folder) you created.
1. Restart Home Assistant
1. In the HA UI go to "Configuration" -> "Integrations" click "+" and search for "JellyFish Lighting"
1. Enter the host/IP of your Jellyfish Controller.

_**Note:** it is highly recommended to set a static IP for your controller if you haven't already!_

## Patterns

Every pattern saved on your controller appears as an effect on each zone's light, named `Folder/Pattern` (for example `Christmas/Candy Canes`).

### Pattern colors

Each zone light exposes a `pattern_colors` attribute: the distinct, non-black RGB colors of the pattern the zone is running, in the order the pattern lists them (for example `[[255, 0, 0], [0, 255, 0]]` for `Christmas/Red Green`). The controller keeps reporting the last pattern while the zone is off, so the attribute stays populated. Use it to match other lights to whatever the JellyFish is showing:

```yaml
action: light.turn_on
target:
  entity_id: light.porch
data:
  rgb_color: "{{ state_attr('light.jellyfish_front', 'pattern_colors')[0] }}"
```

<img src=".github/images/pattern_colors_template.png" alt="Home Assistant's template editor showing the effect and pattern_colors attributes of a zone running Christmas/Red Green" width="700"/>

### Music Box patterns

If you have a JellyFish Music Box, its music-reactive patterns appear in the effect list under the `_JF-MUSIC` folder (for example `_JF-MUSIC/Music Halloween bar`). Play them like any other pattern, from the light's effect list or from scripts and automations:

```yaml
action: light.turn_on
target:
  entity_id: light.jellyfish_front
data:
  effect: "_JF-MUSIC/Music Halloween bar"
```

Music Box patterns need version 1.3.10 or later of this integration.

### Patterns from the JellyFish app's library

Patterns shown with a cloud icon in the JellyFish app aren't stored on the controller, so the integration can't list them up front. Once you run one from the app, Home Assistant captures it and adds it to the effect list. From then on you can play it from Home Assistant like any other pattern, including in automations and at any brightness.

- Run each library pattern you want once from the app. It shows up in Home Assistant within a few seconds.
- Running a pattern from the app again refreshes Home Assistant's copy, so changes JellyFish makes to its library come through. The brightness it was first captured with is kept as its default.
- Captured patterns are kept across restarts and are deleted when you remove the integration.
- Looks you make in the app without saving them aren't captured.

To remove a captured pattern from the effect list, use the **Forget captured pattern** action. If the pattern is playing on a zone at the time, it's captured again, so turn the zone off or change its pattern first.

```yaml
action: jellyfish_lighting.forget_captured_pattern
data:
  pattern: "Halloween/Lightning Storm"
```

## Changing the controller's address

If your controller gets a new IP address, go to **Settings → Devices & services → JellyFish Lighting**, open the ⋮ menu on the controller's entry and choose **Reconfigure**. Enter the new address and the integration reconnects; your lights, automations and captured patterns are kept.

<img src=".github/images/entry_menu.png" alt="The controller entry's menu, with Download diagnostics and Reconfigure" width="340"/>

Each controller can only be added once. If you add a controller that's already set up, Home Assistant updates the existing entry's address instead of creating a second one.

## Reporting a problem

When you [open an issue](https://github.com/bdunn44/hass-jellyfish-lighting/issues), attach the integration's diagnostics: on the same ⋮ menu, choose **Download diagnostics**. The file lists the firmware version, zones, zone states and connection status. The controller's address, hostname and name are removed.

## Trademark Legal Notices

All product names, trademarks and registered trademarks in the images in this
repository, are property of their respective owners. All images in this
repository are used by the project for identification purposes
only.

The use of these names, trademarks and brands appearing in these image files,
do not imply endorsement.

[jellyfish-lighting]: https://jellyfishlighting.com/
[commits-badge]: https://img.shields.io/github/commit-activity/y/bdunn44/hass-jellyfish-lighting?style=flat-square
[commits]: https://github.com/bdunn44/hass-jellyfish-lighting/commits/master
[releases]: https://github.com/bdunn44/hass-jellyfish-lighting/releases
[downloads-badge]: https://img.shields.io/github/downloads/bdunn44/hass-jellyfish-lighting/total?style=flat-square
[hacs]: https://github.com/hacs/integration
[hacsbadge]: https://img.shields.io/badge/hacs-default-orange.svg?style=flat-square
[forum-badge]: https://img.shields.io/badge/community-forum-yellow.svg?style=flat-square
[forum]: https://community.home-assistant.io/
[license-badge]: https://img.shields.io/github/license/bdunn44/hass-jellyfish-lighting?style=flat-square
[releases-badge]: https://img.shields.io/github/v/release/bdunn44/hass-jellyfish-lighting?include_prereleases&style=flat-square
[buymecoffee]: https://www.buymeacoffee.com/bdunn44
[buymecoffee-badge]: https://img.shields.io/badge/buy%20me%20a%20coffee-donate-yellow.svg?style=flat-square
