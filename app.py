"""
Aerospace Screw Strength Calculator
-----------------------------------

A GitHub-ready desktop calculator for early fastener screening.

Focus:
- screw/thread strength
- recess/drive torque capacity
- aerospace application demand checks
- simplified fatigue screening
- clear visuals for requirement vs. capacity

Run:
    python app.py

Install:
    pip install -r requirements.txt

Warning:
This is an educational/demo estimator, not a certified aerospace design tool.
"""

from __future__ import annotations

import csv
import math
import tkinter as tk
from dataclasses import dataclass
from pathlib import Path
from tkinter import ttk, messagebox

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure


APP_TITLE = "Aerospace Screw Strength Calculator"


@dataclass
class Material:
    name: str
    yield_mpa: float
    ultimate_mpa: float
    proof_ratio: float
    endurance_ratio: float
    note: str


@dataclass
class Application:
    name: str
    required_clamp_load_n: float
    required_torque_nm: float
    cyclic_stress_mpa: float
    required_cycles: float
    vibration_note: str


DEFAULT_MATERIALS = [
    Material("Low carbon steel", 250.0, 400.0, 0.60, 0.35, "General baseline steel"),
    Material("Aerospace alloy steel estimate", 940.0, 1040.0, 0.85, 0.45, "High-strength steel estimate"),
    Material("Stainless A286 estimate", 725.0, 895.0, 0.75, 0.40, "High-temp aerospace stainless estimate"),
    Material("Titanium Grade 5", 880.0, 950.0, 0.70, 0.35, "Ti-6Al-4V estimate"),
    Material("Aluminum 7075-T6", 505.0, 570.0, 0.60, 0.25, "High-strength aluminum estimate"),
]


DEFAULT_APPLICATIONS = [
    Application(
        "Cabin interior panel fastener",
        required_clamp_load_n=600.0,
        required_torque_nm=1.5,
        cyclic_stress_mpa=80.0,
        required_cycles=100_000,
        vibration_note="Low to moderate vibration, repeated maintenance access",
    ),
    Application(
        "Seat track / seat structure fastener",
        required_clamp_load_n=2500.0,
        required_torque_nm=6.0,
        cyclic_stress_mpa=180.0,
        required_cycles=500_000,
        vibration_note="Higher structural demand and repeated passenger load cycles",
    ),
    Application(
        "Access panel / service panel fastener",
        required_clamp_load_n=1200.0,
        required_torque_nm=3.0,
        cyclic_stress_mpa=120.0,
        required_cycles=250_000,
        vibration_note="Repeated removal, vibration, and service environment",
    ),
    Application(
        "Engine nacelle / fairing fastener",
        required_clamp_load_n=3000.0,
        required_torque_nm=8.0,
        cyclic_stress_mpa=220.0,
        required_cycles=1_000_000,
        vibration_note="Higher vibration and thermal environment",
    ),
    Application(
        "Fuel system cover / sealed joint fastener",
        required_clamp_load_n=1800.0,
        required_torque_nm=4.5,
        cyclic_stress_mpa=150.0,
        required_cycles=500_000,
        vibration_note="Sealing, retention, corrosion, and vibration sensitivity",
    ),
]


def metric_thread_stress_area_mm2(major_diameter_mm: float, pitch_mm: float) -> float:
    effective_diameter = major_diameter_mm - 0.9382 * pitch_mm
    if effective_diameter <= 0:
        raise ValueError("Major diameter must be larger than 0.9382 × pitch.")
    return math.pi / 4.0 * effective_diameter**2


def axial_load_n(stress_area_mm2: float, strength_mpa: float) -> float:
    return stress_area_mm2 * strength_mpa


def working_load_n(yield_load_n: float, proof_ratio: float, safety_factor: float) -> float:
    if safety_factor <= 0:
        raise ValueError("Safety factor must be greater than zero.")
    return yield_load_n * proof_ratio / safety_factor


def torque_from_clamp_load_nmm(load_n: float, major_diameter_mm: float, nut_factor: float) -> float:
    return nut_factor * load_n * major_diameter_mm


def recess_torque_capacity_nmm(
    yield_mpa: float,
    recess_depth_mm: float,
    recess_effective_radius_mm: float,
    number_of_lobes: int,
    contact_fraction: float,
    safety_factor: float,
) -> float:
    if recess_depth_mm <= 0:
        raise ValueError("Recess depth must be greater than zero.")
    if recess_effective_radius_mm <= 0:
        raise ValueError("Recess effective radius must be greater than zero.")
    if number_of_lobes <= 0:
        raise ValueError("Contact zones must be greater than zero.")
    if not (0 < contact_fraction <= 1):
        raise ValueError("Contact fraction must be between 0 and 1.")
    if safety_factor <= 0:
        raise ValueError("Safety factor must be greater than zero.")

    shear_yield_mpa = 0.577 * yield_mpa
    allowable_shear_mpa = shear_yield_mpa / safety_factor
    effective_contact_area_mm2 = (
        number_of_lobes
        * contact_fraction
        * recess_depth_mm
        * recess_effective_radius_mm
    )
    return allowable_shear_mpa * effective_contact_area_mm2 * recess_effective_radius_mm


def estimated_fatigue_life_cycles(
    ultimate_mpa: float,
    endurance_ratio: float,
    cyclic_stress_mpa: float,
) -> float:
    """
    Simple Basquin-style fatigue estimate.

    Assumes:
    - reference high-cycle endurance stress = endurance_ratio × ultimate strength
    - endurance point at 1e6 cycles
    - fatigue strength at 1e3 cycles ≈ 0.9 × ultimate strength
    - log-log interpolation/extrapolation

    This is only a screening calculation.
    """
    if cyclic_stress_mpa <= 0:
        return float("inf")

    stress_1e3 = 0.90 * ultimate_mpa
    stress_1e6 = endurance_ratio * ultimate_mpa

    if cyclic_stress_mpa <= stress_1e6:
        return 1e6

    if cyclic_stress_mpa >= stress_1e3:
        return 1e3

    log_s1 = math.log10(stress_1e3)
    log_s2 = math.log10(stress_1e6)
    log_n1 = 3.0
    log_n2 = 6.0

    slope = (log_s2 - log_s1) / (log_n2 - log_n1)
    log_n = log_n1 + (math.log10(cyclic_stress_mpa) - log_s1) / slope

    return 10**log_n


def nmm_to_nm(value_nmm: float) -> float:
    return value_nmm / 1000.0


def n_to_lbf(value_n: float) -> float:
    return value_n * 0.224809


def nm_to_lbin(value_nm: float) -> float:
    return value_nm * 8.85075


def margin_percent(capacity: float, demand: float) -> float:
    if demand <= 0:
        return float("inf")
    return 100.0 * (capacity / demand - 1.0)


def pass_fail(capacity: float, demand: float) -> str:
    return "PASS" if capacity >= demand else "FAIL"


def load_materials_from_csv(path: Path) -> list[Material]:
    if not path.exists():
        return DEFAULT_MATERIALS

    materials: list[Material] = []
    with path.open("r", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        for row in reader:
            materials.append(
                Material(
                    name=row["name"],
                    yield_mpa=float(row["yield_mpa"]),
                    ultimate_mpa=float(row["ultimate_mpa"]),
                    proof_ratio=float(row["proof_ratio"]),
                    endurance_ratio=float(row["endurance_ratio"]),
                    note=row.get("note", ""),
                )
            )

    return materials or DEFAULT_MATERIALS


class AerospaceScrewApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()

        self.title(APP_TITLE)
        self.geometry("1280x780")
        self.minsize(1120, 700)

        self.materials = load_materials_from_csv(Path("materials.csv"))
        self.material_by_name = {m.name: m for m in self.materials}
        self.application_by_name = {a.name: a for a in DEFAULT_APPLICATIONS}

        self.inputs: dict[str, tk.StringVar] = {}

        self._configure_style()
        self._build_layout()
        self._calculate()

    def _configure_style(self) -> None:
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("Header.TLabel", font=("Segoe UI", 16, "bold"))
        style.configure("Subheader.TLabel", font=("Segoe UI", 10, "bold"))
        style.configure("StatusPass.TLabel", font=("Segoe UI", 13, "bold"), foreground="green")
        style.configure("StatusFail.TLabel", font=("Segoe UI", 13, "bold"), foreground="red")

    def _build_layout(self) -> None:
        container = ttk.Frame(self, padding=12)
        container.pack(fill="both", expand=True)

        ttk.Label(container, text="Aerospace Screw Strength Calculator", style="Header.TLabel").pack(anchor="w")
        ttk.Label(
            container,
            text="Early screening for screw strength, recess torque capacity, clamp-load demand, and fatigue demand.",
        ).pack(anchor="w", pady=(0, 8))

        main = ttk.PanedWindow(container, orient="horizontal")
        main.pack(fill="both", expand=True)

        left = ttk.Frame(main)
        center = ttk.Frame(main)
        right = ttk.Frame(main)

        main.add(left, weight=1)
        main.add(center, weight=2)
        main.add(right, weight=3)

        input_box = ttk.LabelFrame(left, text="Inputs", padding=10)
        input_box.pack(fill="both", expand=True, padx=(0, 6))

        result_box = ttk.LabelFrame(center, text="Aerospace Check", padding=10)
        result_box.pack(fill="both", expand=True, padx=6)

        visual_box = ttk.LabelFrame(right, text="Visual Requirements", padding=10)
        visual_box.pack(fill="both", expand=True, padx=(6, 0))

        self._build_inputs(input_box)
        self._build_results(result_box)
        self._build_visuals(visual_box)

        button_row = ttk.Frame(container)
        button_row.pack(fill="x", pady=(8, 0))

        ttk.Button(button_row, text="Calculate", command=self._calculate).pack(side="left")
        ttk.Button(button_row, text="Reset defaults", command=self._reset_defaults).pack(side="left", padx=8)
        ttk.Button(button_row, text="Copy report", command=self._copy_results).pack(side="left")

    def _add_entry(self, parent: ttk.Frame, label: str, key: str, default: str) -> None:
        row = ttk.Frame(parent)
        row.pack(fill="x", pady=2)

        ttk.Label(row, text=label, width=30).pack(side="left")
        var = tk.StringVar(value=default)
        self.inputs[key] = var

        entry = ttk.Entry(row, textvariable=var, width=14)
        entry.pack(side="left", fill="x", expand=True)
        entry.bind("<Return>", lambda _event: self._calculate())

    def _build_inputs(self, parent: ttk.Frame) -> None:
        ttk.Label(parent, text="Aircraft application", style="Subheader.TLabel").pack(anchor="w")
        self.application_var = tk.StringVar(value=DEFAULT_APPLICATIONS[0].name)
        ttk.OptionMenu(
            parent,
            self.application_var,
            DEFAULT_APPLICATIONS[0].name,
            *[a.name for a in DEFAULT_APPLICATIONS],
            command=lambda _value: self._application_changed(),
        ).pack(fill="x", pady=2)

        self._add_entry(parent, "Required clamp load, N", "required_clamp_load", str(DEFAULT_APPLICATIONS[0].required_clamp_load_n))
        self._add_entry(parent, "Required torque capacity, N-m", "required_torque_nm", str(DEFAULT_APPLICATIONS[0].required_torque_nm))
        self._add_entry(parent, "Cyclic stress demand, MPa", "cyclic_stress_mpa", str(DEFAULT_APPLICATIONS[0].cyclic_stress_mpa))
        self._add_entry(parent, "Required fatigue cycles", "required_cycles", str(int(DEFAULT_APPLICATIONS[0].required_cycles)))

        ttk.Separator(parent).pack(fill="x", pady=8)

        ttk.Label(parent, text="Thread and loading", style="Subheader.TLabel").pack(anchor="w")
        self._add_entry(parent, "Major diameter d, mm", "major_diameter", "6.0")
        self._add_entry(parent, "Pitch p, mm", "pitch", "1.0")
        self._add_entry(parent, "Nut factor K", "nut_factor", "0.20")
        self._add_entry(parent, "Safety factor", "safety_factor", "2.0")

        ttk.Separator(parent).pack(fill="x", pady=8)

        ttk.Label(parent, text="Material", style="Subheader.TLabel").pack(anchor="w")
        self.material_var = tk.StringVar(value=self.materials[1].name)
        ttk.OptionMenu(
            parent,
            self.material_var,
            self.materials[1].name,
            *[m.name for m in self.materials],
            command=lambda _value: self._material_changed(),
        ).pack(fill="x", pady=2)

        material = self.materials[1]
        self._add_entry(parent, "Yield strength Sy, MPa", "yield_mpa", str(material.yield_mpa))
        self._add_entry(parent, "Ultimate strength Su, MPa", "ultimate_mpa", str(material.ultimate_mpa))
        self._add_entry(parent, "Proof ratio", "proof_ratio", str(material.proof_ratio))
        self._add_entry(parent, "Endurance ratio", "endurance_ratio", str(material.endurance_ratio))

        ttk.Separator(parent).pack(fill="x", pady=8)

        ttk.Label(parent, text="Recess / drive estimate", style="Subheader.TLabel").pack(anchor="w")
        self._add_entry(parent, "Recess depth, mm", "recess_depth", "2.0")
        self._add_entry(parent, "Effective recess radius, mm", "recess_radius", "2.2")
        self._add_entry(parent, "Contact zones", "number_lobes", "6")
        self._add_entry(parent, "Contact fraction", "contact_fraction", "0.35")

    def _build_results(self, parent: ttk.Frame) -> None:
        self.overall_status = ttk.Label(parent, text="", style="StatusPass.TLabel")
        self.overall_status.pack(anchor="w", pady=(0, 8))

        self.results_text = tk.Text(parent, wrap="word", font=("Consolas", 10))
        self.results_text.pack(fill="both", expand=True)

    def _build_visuals(self, parent: ttk.Frame) -> None:
        self.figure = Figure(figsize=(6.2, 5.6), dpi=100)
        self.ax_bar = self.figure.add_subplot(211)
        self.ax_fatigue = self.figure.add_subplot(212)

        self.canvas = FigureCanvasTkAgg(self.figure, master=parent)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)

        self.visual_summary = tk.Text(parent, height=7, wrap="word", font=("Segoe UI", 9))
        self.visual_summary.pack(fill="x", pady=(8, 0))

    def _material_changed(self) -> None:
        material = self.material_by_name[self.material_var.get()]
        self.inputs["yield_mpa"].set(str(material.yield_mpa))
        self.inputs["ultimate_mpa"].set(str(material.ultimate_mpa))
        self.inputs["proof_ratio"].set(str(material.proof_ratio))
        self.inputs["endurance_ratio"].set(str(material.endurance_ratio))
        self._calculate()

    def _application_changed(self) -> None:
        app = self.application_by_name[self.application_var.get()]
        self.inputs["required_clamp_load"].set(str(app.required_clamp_load_n))
        self.inputs["required_torque_nm"].set(str(app.required_torque_nm))
        self.inputs["cyclic_stress_mpa"].set(str(app.cyclic_stress_mpa))
        self.inputs["required_cycles"].set(str(int(app.required_cycles)))
        self._calculate()

    def _get_float(self, key: str) -> float:
        try:
            return float(self.inputs[key].get())
        except ValueError as exc:
            raise ValueError(f"Invalid number for {key.replace('_', ' ')}.") from exc

    def _get_int(self, key: str) -> int:
        try:
            return int(float(self.inputs[key].get()))
        except ValueError as exc:
            raise ValueError(f"Invalid integer for {key.replace('_', ' ')}.") from exc

    def _read_inputs(self) -> dict[str, float | int]:
        data = {
            "required_clamp_load": self._get_float("required_clamp_load"),
            "required_torque_nm": self._get_float("required_torque_nm"),
            "cyclic_stress_mpa": self._get_float("cyclic_stress_mpa"),
            "required_cycles": self._get_float("required_cycles"),
            "d_mm": self._get_float("major_diameter"),
            "pitch_mm": self._get_float("pitch"),
            "nut_factor": self._get_float("nut_factor"),
            "safety_factor": self._get_float("safety_factor"),
            "yield_mpa": self._get_float("yield_mpa"),
            "ultimate_mpa": self._get_float("ultimate_mpa"),
            "proof_ratio": self._get_float("proof_ratio"),
            "endurance_ratio": self._get_float("endurance_ratio"),
            "recess_depth_mm": self._get_float("recess_depth"),
            "recess_radius_mm": self._get_float("recess_radius"),
            "number_lobes": self._get_int("number_lobes"),
            "contact_fraction": self._get_float("contact_fraction"),
        }

        if data["d_mm"] <= 0 or data["pitch_mm"] <= 0:
            raise ValueError("Diameter and pitch must be greater than zero.")
        if data["safety_factor"] <= 0:
            raise ValueError("Safety factor must be greater than zero.")
        if not (0 < data["proof_ratio"] <= 1):
            raise ValueError("Proof ratio must be between 0 and 1.")
        if not (0 < data["endurance_ratio"] <= 1):
            raise ValueError("Endurance ratio must be between 0 and 1.")
        if data["yield_mpa"] <= 0 or data["ultimate_mpa"] <= 0:
            raise ValueError("Material strengths must be greater than zero.")

        return data

    def _calculate_values(self) -> dict[str, float | str]:
        data = self._read_inputs()

        stress_area = metric_thread_stress_area_mm2(data["d_mm"], data["pitch_mm"])
        yield_load = axial_load_n(stress_area, data["yield_mpa"])
        ultimate_load = axial_load_n(stress_area, data["ultimate_mpa"])
        work_load = working_load_n(yield_load, data["proof_ratio"], data["safety_factor"])

        torque_to_work_nmm = torque_from_clamp_load_nmm(work_load, data["d_mm"], data["nut_factor"])
        torque_to_yield_nmm = torque_from_clamp_load_nmm(yield_load, data["d_mm"], data["nut_factor"])

        recess_capacity_nmm = recess_torque_capacity_nmm(
            yield_mpa=data["yield_mpa"],
            recess_depth_mm=data["recess_depth_mm"],
            recess_effective_radius_mm=data["recess_radius_mm"],
            number_of_lobes=data["number_lobes"],
            contact_fraction=data["contact_fraction"],
            safety_factor=data["safety_factor"],
        )

        recess_capacity_nm = nmm_to_nm(recess_capacity_nmm)
        work_torque_nm = nmm_to_nm(torque_to_work_nmm)
        yield_torque_nm = nmm_to_nm(torque_to_yield_nmm)

        usable_torque_nm = min(work_torque_nm, recess_capacity_nm)
        limiting_mode = (
            "Recess/drive controls"
            if recess_capacity_nm < work_torque_nm
            else "Thread/clamp-load controls"
        )

        fatigue_cycles = estimated_fatigue_life_cycles(
            ultimate_mpa=data["ultimate_mpa"],
            endurance_ratio=data["endurance_ratio"],
            cyclic_stress_mpa=data["cyclic_stress_mpa"],
        )

        clamp_status = pass_fail(work_load, data["required_clamp_load"])
        torque_status = pass_fail(usable_torque_nm, data["required_torque_nm"])
        fatigue_status = pass_fail(fatigue_cycles, data["required_cycles"])

        overall_status = "PASS" if all(
            status == "PASS" for status in [clamp_status, torque_status, fatigue_status]
        ) else "FAIL"

        return {
            **data,
            "stress_area": stress_area,
            "yield_load": yield_load,
            "ultimate_load": ultimate_load,
            "work_load": work_load,
            "work_torque_nm": work_torque_nm,
            "yield_torque_nm": yield_torque_nm,
            "recess_capacity_nm": recess_capacity_nm,
            "usable_torque_nm": usable_torque_nm,
            "limiting_mode": limiting_mode,
            "fatigue_cycles": fatigue_cycles,
            "clamp_status": clamp_status,
            "torque_status": torque_status,
            "fatigue_status": fatigue_status,
            "overall_status": overall_status,
            "clamp_margin": margin_percent(work_load, data["required_clamp_load"]),
            "torque_margin": margin_percent(usable_torque_nm, data["required_torque_nm"]),
            "fatigue_margin": margin_percent(fatigue_cycles, data["required_cycles"]),
        }

    def _calculate(self) -> None:
        try:
            values = self._calculate_values()
            self._update_results(values)
            self._update_visuals(values)
        except Exception as exc:
            messagebox.showerror("Calculation error", str(exc))

    def _update_results(self, values: dict[str, float | str]) -> None:
        status_style = "StatusPass.TLabel" if values["overall_status"] == "PASS" else "StatusFail.TLabel"
        self.overall_status.configure(
            text=f"Overall aerospace screen: {values['overall_status']}",
            style=status_style,
        )

        app = self.application_by_name[self.application_var.get()]

        text = f"""
APPLICATION
-----------
Selected use case:            {self.application_var.get()}
Aircraft demand note:         {app.vibration_note}

REQUIREMENTS
------------
Required clamp load:          {values["required_clamp_load"]:10.1f} N
Required torque capacity:     {values["required_torque_nm"]:10.3f} N-m
Cyclic stress demand:         {values["cyclic_stress_mpa"]:10.1f} MPa
Required fatigue cycles:      {values["required_cycles"]:10.0f}

FASTENER INPUT
--------------
Material:                     {self.material_var.get()}
Major diameter:               {values["d_mm"]:10.3f} mm
Pitch:                        {values["pitch_mm"]:10.3f} mm
Safety factor:                {values["safety_factor"]:10.3f}
Recess depth:                 {values["recess_depth_mm"]:10.3f} mm

CAPACITY ESTIMATES
------------------
Thread stress area:           {values["stress_area"]:10.3f} mm^2
Working clamp load:           {values["work_load"]:10.1f} N      ({n_to_lbf(values["work_load"]):10.1f} lbf)
Torque to working load:       {values["work_torque_nm"]:10.3f} N-m    ({nm_to_lbin(values["work_torque_nm"]):10.2f} lb-in)
Recess torque capacity:       {values["recess_capacity_nm"]:10.3f} N-m    ({nm_to_lbin(values["recess_capacity_nm"]):10.2f} lb-in)
Usable torque capacity:       {values["usable_torque_nm"]:10.3f} N-m
Limiting mode:                {values["limiting_mode"]}

AEROSPACE REQUIREMENT CHECK
---------------------------
Clamp-load check:             {values["clamp_status"]}   margin = {values["clamp_margin"]:8.1f} %
Torque-capacity check:        {values["torque_status"]}   margin = {values["torque_margin"]:8.1f} %
Fatigue-cycle check:          {values["fatigue_status"]}   margin = {values["fatigue_margin"]:8.1f} %

Estimated fatigue life:       {values["fatigue_cycles"]:10.0f} cycles

NOTES
-----
1. Fatigue is a simplified screening estimate.
2. Real aerospace acceptance requires test data, standards, drawing requirements, installation controls, and traceable material data.
3. Use this tool to compare concepts, not to release a design.
""".strip()

        self.results_text.delete("1.0", tk.END)
        self.results_text.insert(tk.END, text)

    def _update_visuals(self, values: dict[str, float | str]) -> None:
        labels = ["Clamp\nload", "Torque\ncapacity", "Fatigue\ncycles"]
        demands = [
            values["required_clamp_load"],
            values["required_torque_nm"],
            values["required_cycles"],
        ]
        capacities = [
            values["work_load"],
            values["usable_torque_nm"],
            values["fatigue_cycles"],
        ]
        ratios = [capacity / demand if demand > 0 else 0 for capacity, demand in zip(capacities, demands)]

        self.ax_bar.clear()
        x = range(len(labels))
        self.ax_bar.bar(x, ratios)
        self.ax_bar.axhline(1.0, linestyle="--", linewidth=1.5)
        self.ax_bar.set_xticks(list(x))
        self.ax_bar.set_xticklabels(labels)
        self.ax_bar.set_ylabel("Capacity / Requirement")
        self.ax_bar.set_title("Aerospace Requirement Margin")
        self.ax_bar.grid(True, axis="y")

        for i, ratio in enumerate(ratios):
            self.ax_bar.text(i, ratio, f"{ratio:.2f}x", ha="center", va="bottom")

        self.ax_fatigue.clear()

        cycles = [10**x for x in [3, 3.5, 4, 4.5, 5, 5.5, 6]]
        stresses = []
        ultimate = values["ultimate_mpa"]
        endurance = values["endurance_ratio"] * ultimate
        stress_1e3 = 0.90 * ultimate
        stress_1e6 = endurance

        log_s1 = math.log10(stress_1e3)
        log_s2 = math.log10(stress_1e6)
        slope = (log_s2 - log_s1) / (6.0 - 3.0)

        for n in cycles:
            log_n = math.log10(n)
            stress = 10 ** (log_s1 + slope * (log_n - 3.0))
            stresses.append(stress)

        self.ax_fatigue.plot(cycles, stresses, linewidth=2, label="Estimated fatigue curve")
        self.ax_fatigue.scatter(
            [values["required_cycles"]],
            [values["cyclic_stress_mpa"]],
            s=60,
            label="Application demand",
        )
        self.ax_fatigue.set_xscale("log")
        self.ax_fatigue.set_xlabel("Cycles")
        self.ax_fatigue.set_ylabel("Stress amplitude, MPa")
        self.ax_fatigue.set_title("Simplified Fatigue Screen")
        self.ax_fatigue.grid(True, which="both")
        self.ax_fatigue.legend()

        self.figure.tight_layout()
        self.canvas.draw()

        summary = (
            f"Overall screen: {values['overall_status']}\n"
            f"Clamp margin: {values['clamp_margin']:.1f}%\n"
            f"Torque margin: {values['torque_margin']:.1f}%\n"
            f"Fatigue margin: {values['fatigue_margin']:.1f}%\n"
            f"Main limit: {values['limiting_mode']}"
        )

        self.visual_summary.delete("1.0", tk.END)
        self.visual_summary.insert(tk.END, summary)

    def _copy_results(self) -> None:
        text = self.results_text.get("1.0", tk.END).strip()
        self.clipboard_clear()
        self.clipboard_append(text)
        self.update()
        messagebox.showinfo("Copied", "Report copied to clipboard.")

    def _reset_defaults(self) -> None:
        self.application_var.set(DEFAULT_APPLICATIONS[0].name)
        self.material_var.set(self.materials[1].name)

        app = DEFAULT_APPLICATIONS[0]
        material = self.materials[1]

        defaults = {
            "required_clamp_load": str(app.required_clamp_load_n),
            "required_torque_nm": str(app.required_torque_nm),
            "cyclic_stress_mpa": str(app.cyclic_stress_mpa),
            "required_cycles": str(int(app.required_cycles)),
            "major_diameter": "6.0",
            "pitch": "1.0",
            "nut_factor": "0.20",
            "safety_factor": "2.0",
            "yield_mpa": str(material.yield_mpa),
            "ultimate_mpa": str(material.ultimate_mpa),
            "proof_ratio": str(material.proof_ratio),
            "endurance_ratio": str(material.endurance_ratio),
            "recess_depth": "2.0",
            "recess_radius": "2.2",
            "number_lobes": "6",
            "contact_fraction": "0.35",
        }

        for key, value in defaults.items():
            self.inputs[key].set(value)

        self._calculate()


if __name__ == "__main__":
    app = AerospaceScrewApp()
    app.mainloop()
