# Trafford Bin Collection

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://github.com/hacs/integration)
[![GitHub release](https://img.shields.io/github/release/matt-volp/trafford-bin-collection.svg)](https://github.com/matt-volp/trafford-bin-collection/releases)
[![License](https://img.shields.io/github/license/matt-volp/trafford-bin-collection.svg)](LICENSE)

A custom integration for Home Assistant that tracks bin collection schedules for Trafford Council, Greater Manchester. Stay on top of your recycling and waste collection days with automated sensors.

## Features

- 🗑️ **Multi-Bin Support**: Track all four bin types (Green, Black, Grey, and Blue)
- 🔔 **Per Bin Sensors**: Track next collection date and days until collection for each bin
- ⚙️ **Easy Configuration**: Simple UI-based setup
- 🌍 **Multi-Language Support**: Set up available in 16 languages

## Installation

### HACS (Recommended)

1. Open HACS in your Home Assistant instance
2. Click the three dots in the top right corner and select "Custom repositories"
3. Add the repository URL: `https://github.com/matt-volp/trafford-bin-collection`
4. Select type: "Integration"
5. Click "Add"
6. Search for "Trafford Bin Collection" in HACS
7. Click "Download"
8. Restart Home Assistant

### Manual Installation

1. Download `trafford_bin_collection.zip` from the latest release on the [releases page](https://github.com/matt-volp/trafford-bin-collection/releases)
2. Create a `trafford_bin_collection` folder inside your Home Assistant's `custom_components` directory
3. Extract the contents of the zip into that folder, so `manifest.json` is at `custom_components/trafford_bin_collection/manifest.json`
4. Restart Home Assistant

## Configuration

1. In Home Assistant, go to **Settings** → **Devices & Services**
2. Click **+ Add Integration**
3. Search for "Trafford Bin Collection"
4. Select your collection **weekday** (Monday, Tuesday, Wednesday, Thursday or Friday)
5. Select your collection **calendar** (A or B)
6. Click **Submit**

### Finding Your Collection Schedule

To determine your collection weekday and calendar:

- Visit the [Trafford Council website](https://www.trafford.gov.uk/)
- Enter your postcode to find your bin collection schedule
- Note your collection day and whether you're on Calendar A or B

## Entities Created

Once configured, the integration creates the following entities:

### Sensors

**General Collection Information:**

- `sensor.collection_day`: Your collection day (Monday, Tuesday, Wednesday, Thursday or Friday)
- `sensor.next_collection`: Date of the next bin collection
- `sensor.next_bin_type`: Which bin will be collected next (As the green bin is collected every week, this is omitted from this sensor).
- `sensor.days_until_next_collection`: Number of days until the next collection

**Per-Bin Sensors:**

- `sensor.green_bin_next_collection`: Next Green bin collection date
- `sensor.green_bin_days_until_next_collection`: Days until next Green bin collection
- `sensor.black_bin_next_collection`: Next Black bin collection date
- `sensor.black_bin_days_until_next_collection`: Days until next Black bin collection
- `sensor.grey_bin_next_collection`: Next Grey bin collection date
- `sensor.grey_bin_days_until_next_collection`: Days until next Grey bin collection
- `sensor.blue_bin_next_collection`: Next Blue bin collection date
- `sensor.blue_bin_days_until_next_collection`: Days until next Blue bin collection

### Binary Sensors

- `binary_sensor.collection_change`: ON from a week before a planned change to your collections until it's over, such as moved or suspended collections at Christmas and New Year (the reason is in the `message` attribute)

> **Service disruptions:** earlier versions had a `binary_sensor.service_disruption` entity that read the council's disruptions page. Since October 2026 the council website blocks automated requests, so that sensor was removed in 1.1.0 and is deleted automatically when you upgrade. Check [trafford.gov.uk/bin-disruptions](https://www.trafford.gov.uk/bin-disruptions) for unplanned disruptions.

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## Support

If you encounter any issues or have questions:

- [Open an issue](https://github.com/matt-volp/trafford-bin-collection/issues) on GitHub
- Check existing issues for solutions

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- Built for the Home Assistant community
- Data sourced from Trafford Council bin collection schedules

---

**Note**: This is an unofficial integration and is not affiliated with Trafford Council.
