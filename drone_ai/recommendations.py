
def get_recommendations(detections):
    """
    Generate suggested actions based on YOLO detection labels.
    These are general demonstration recommendations,
    not professional plant disease diagnoses.
    """

    if not detections:
        return [
            "No objects were detected by the AI model.",
            "Capture another clear plant image for inspection."
        ]

    recommendations = []

    for detection in detections:
        label = detection["class"].lower()

        if "healthy" in label:
            recommendations.append(
                "Plant appears healthy according to the model. "
                "Continue regular monitoring."
            )

        elif "blight" in label:
            recommendations.append(
                "Possible blight detected. Isolate the affected plant "
                "and seek confirmation before treatment."
            )

        elif "spot" in label:
            recommendations.append(
                "Possible leaf spot detected. Inspect nearby plants "
                "and monitor leaf condition."
            )

        elif "rust" in label:
            recommendations.append(
                "Possible rust symptoms detected. Check affected leaves "
                "and avoid unnecessary leaf wetness."
            )

        else:
            recommendations.append(
                f"Possible issue identified as '{detection['class']}'. "
                "Inspect the plant and verify the finding."
            )

    return list(dict.fromkeys(recommendations))
