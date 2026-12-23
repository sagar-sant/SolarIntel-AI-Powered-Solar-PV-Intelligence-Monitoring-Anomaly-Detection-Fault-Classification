from backend.app.services.preprocessing_service import validate_signal_data

dataset_id = "1cb2dc87-16d1-410a-a4c6-b6ccf5a7809d"

result = validate_signal_data(
    dataset_id=dataset_id,
    selected_columns=["Ipv", "Vpv", "Vdc"],
)

print("\nPREPROCESSING VALIDATION RESULTS")
print("--------------------------------")
print("Filename:", result["filename"])
print("Rows:", result["rows"])
print("Signals:", result["columns"])
print("Duration:", result["duration_seconds"], "seconds")
print("Time samples:", len(result["time"]))

for name, values in result["signals"].items():
    print(
        f"{name}: "
        f"samples={len(values)}, "
        f"finite={sum(__import__('numpy').isfinite(values))}, "
        f"minimum={__import__('numpy').nanmin(values):.6f}, "
        f"maximum={__import__('numpy').nanmax(values):.6f}"
    )

