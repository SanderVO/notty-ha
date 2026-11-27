<p align="center">
  <img src="assets/icon.png" width="140" alt="Notty / Revo-loo">
</p>

# Notty / Revo-loo for Home Assistant

Monitor and control your **Revo-loo One** (and other devices that use the NOTTY
Smart Pet app) from Home Assistant — no cloud app needed on your phone while
you're at home.

> This is an unofficial integration. It talks to the same cloud service the
> NOTTY app uses, so it needs an internet connection and a NOTTY account.

## What you get

- **Litter box**: cleaning status, cleanings today, total visits, days of litter
  and waste-bag left, mode, last event, automatic-clean delay
- **Settings**: do-not-disturb, panel lock, schedules on/off, litter lifespan,
  waste-bag cycle
- **Pets**: weight, visits, time in box, birthday — plus add, edit and delete
  pet profiles from Home Assistant
- **Feeder / fountain** (if you own one): portions, desiccant and filter days,
  battery, UV sterilisation, feed and sterilize buttons
- **Graphs**: sensors keep long-term statistics, so history cards work
- **Notifications count** for the app's message list

Cleaning itself cannot be started from Home Assistant — the app has no such
command, only the physical button on the box. The integration tells you when a
cycle starts and finishes, so automations can react to it.

## Requirements

- Home Assistant 2024.6 or newer
- [HACS](https://hacs.xyz) (recommended)
- Your devices already set up in the NOTTY Smart Pet app
- The email address you use for that account

## Installation

### With HACS

1. Open **HACS → Integrations**
2. Click the three dots (⋮) in the top right → **Custom repositories**
3. Paste `https://github.com/SanderVO/notty-ha` and choose **Integration**
4. Search for **Notty / Revo-loo** and install it
5. Restart Home Assistant

### Manually

Copy the folder `custom_components/notty` into your Home Assistant
`config/custom_components/` directory and restart.

## Setup

1. Go to **Settings → Devices & Services → Add integration**
2. Search for **Notty / Revo-loo**
3. Enter your email and select your region
4. Check your inbox: a six-digit code arrives within a minute
5. Type the code into Home Assistant

That's it. You can stay logged in to the NOTTY app; it doesn't interfere.

## Everyday use

Once set up, each device becomes its own entry under **Settings → Devices &
Services → Notty / Revo-loo**, and every pet appears as a child device of the
litter box.

Handy starting points:

- **Automation**: notify when a cleaning cycle finishes
  (trigger on the *Cleaning* binary sensor going from on to off)
- **Automation**: remind yourself when *Waste bag days left* drops below 2
- **Card**: history graph of *Cleanings today* or a pet's *Weight*

## Adding or editing pets

Use **Developer Tools → Actions**:

| Action | What it does |
|---|---|
| `notty.add_pet` | create a pet (name, sex, breed, birthday, weight) |
| `notty.update_pet` | change an existing pet |
| `notty.delete_pet` | remove a pet (permanent) |
| `notty.associate_pet` | attribute a pet's visits to a specific box |
| `notty.set_default_pet` | mark a pet as the primary one |

Example:

```yaml
action: notty.add_pet
data:
  name: YourCat
  sex: female
  breed: British Shorthair
  birthday: "2023-05-01"
  weight: 4.2
```

The new pet appears within a minute — no restart needed.

Other available actions include `notty.feed`, `notty.sterilize`,
`notty.set_uvc`, `notty.set_lock`, `notty.add_plan`, `notty.delete_plan`,
`notty.set_alias` and `notty.check_firmware`.

## Graphs

Sensors are recorded as long-term statistics, so the built-in cards just work:

```yaml
type: statistics-graph
title: Cleanings per day
entities:
  - sensor.<your_box>_cleanings_today
period: day
days_to_show: 14
chart_type: bar
stat_types: [change]
```

## Time zones

The vendor's clock runs on **Asia/Shanghai**, so its "today" starts at 17:00
Amsterdam time. Anything that must match *your* day is therefore calculated
locally:

- pet **Visits today / yesterday** and **Time in box today** are counted from
  the notification timestamps (which carry real UTC)
- event times are converted to your Home Assistant time zone

Where a value can only come from the vendor's daily counters (for example
*Cleanings today*, or when notifications are unavailable), the entity carries a
`source` attribute saying so — `messages` means local day, `cloud (server day)`
means it still follows the vendor's midnight.

## Troubleshooting

**No email arrives.** Check spam, wait a minute and try again. Make sure the
address matches the account in the app.

**"Invalid code".** Request a fresh code — older ones expire and only the most
recent one is valid. Codes are single use.

**Everything shows "unavailable" after a few weeks.** The cloud session expired.
Home Assistant will ask you to sign in again: enter the code from the new email.

**A pet or device is missing.** Open the integration, click **Reload**. New
devices and pets are picked up on the next refresh.

**Feeder or fountain sensors show "unknown".** Those models are supported but
have not been tested on real hardware yet; open an issue with your device model.

## Removing

Delete the integration under **Settings → Devices & Services**. Nothing is
changed on your NOTTY account.

## Notes

- Devices are controlled through the vendor's cloud; there is no local API.
- The firmware update entity is experimental. A failed update cannot be rolled
  back from Home Assistant — use the app for firmware if you are unsure.
- Not affiliated with Notty, Revo-loo or PetNovations.

## Credits

Login flow cross-checked with the independent
[Repsay/notty](https://github.com/Repsay/notty) integration.
