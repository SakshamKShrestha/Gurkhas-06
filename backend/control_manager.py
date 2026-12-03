from backend.config import ZONES, THRESHOLDS
from backend.database import save_control, load_controls
from backend.cloud_sync import sync_control, load_cloud_controls


controls = {zone: {} for zone in ZONES}


def restore_controls():
    local_controls = load_controls()
    cloud_controls = load_cloud_controls()

    controls.clear()

    for zone in ZONES:
        controls[zone] = {}

    # Restore local settings first.
    for command in local_controls:
        zone_id = command["zone_id"]
        parameter = command["parameter"]
        target = command["target"]

        if zone_id in controls:
            controls[zone_id][parameter] = target

    # Cloud settings take priority when available.
    if cloud_controls is not None:
        cloud_keys = set()

        for command in cloud_controls:
            zone_id = command["zone_id"]
            parameter = command["parameter"]
            target = command["target"]

            if zone_id in controls:
                controls[zone_id][parameter] = target
                cloud_keys.add((zone_id, parameter))

        # Upload local settings that aren't in the cloud yet.
        for command in local_controls:
            key = (command["zone_id"], command["parameter"])

            if key not in cloud_keys:
                sync_control(
                    command["zone_id"],
                    command["parameter"],
                    command["target"]
                )


def request_correction(zone_id, parameter):
    minimum, maximum = THRESHOLDS[parameter]

    target = (minimum + maximum) / 2

    # Save locally first so the correction is not lost.
    save_control(zone_id, parameter, target)

    controls[zone_id][parameter] = target

    # Attempt cloud synchronization.
    sync_control(zone_id, parameter, target)


def get_controls(zone_id):
    return {
        "zone_id": zone_id,
        "corrections": controls[zone_id].copy()
    }