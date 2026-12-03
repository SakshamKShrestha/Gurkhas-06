
from backend.database import (
    get_connection,
    initialize_database
)


def reset_demo():
    initialize_database()

    with get_connection() as connection:
        result = connection.execute(
            "DELETE FROM controls"
        )

        removed = result.rowcount
        connection.commit()

    print("=" * 45)
    print("GREEN GUARDIAN - DEMO RESET")
    print("=" * 45)
    print(f"Correction targets cleared: {removed}")
    print()
    print("Expected simulation conditions:")
    print("Zone A: GREEN  - Stable")
    print("Zone B: YELLOW - High temperature")
    print("Zone C: RED    - Three environmental issues")
    print()
    print("Historical sensor readings preserved.")
    print("Previous alerts preserved.")
    print("Inspection results preserved.")
    print("Farmer accounts preserved.")
    print()
    print("Local demonstration reset completed.")


if __name__ == "__main__":
    reset_demo()
