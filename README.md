# Aerospace Screw Strength Calculator

A local Python GUI app for early aerospace fastener screening.

This project is designed as a GitHub showcase because it combines:

- Python GUI development
- mechanical engineering calculations
- aerospace-style requirement checks
- material presets
- fatigue screening
- visual pass/fail margins

## Features

- Aircraft application presets
- Required clamp-load check
- Required torque-capacity check
- Simplified fatigue-cycle check
- Thread tensile stress area estimate
- Working load estimate
- Recess torque capacity estimate
- Requirement margin graph
- Simplified fatigue demand graph

## Run

Install dependencies:

```bash
pip install -r requirements.txt
```

Run the app:

```bash
python app.py
```

## Files

```text
aerospace-screw-strength-calculator/
├── app.py
├── materials.csv
├── requirements.txt
├── README.md
└── LICENSE
```

## Application presets

Current presets include:

- Cabin interior panel fastener
- Seat track / seat structure fastener
- Access panel / service panel fastener
- Engine nacelle / fairing fastener
- Fuel system cover / sealed joint fastener

These are example demand cases for screening and demonstration. They are not official design values.

## Main checks

The app compares fastener capacity to application demand:

```text
capacity / requirement >= 1.0 means pass
capacity / requirement < 1.0 means fail
```

Checks include:

1. Clamp-load margin
2. Torque-capacity margin
3. Fatigue-cycle margin

## Warning

This is not a certified aerospace design tool.

Real approval requires:

- controlled drawings
- real material certifications
- verified geometry
- thread engagement checks
- installation test data
- torque/tension testing
- fatigue testing
- applicable aerospace standards
- engineering review


