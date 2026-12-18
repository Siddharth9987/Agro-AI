from typing import Dict, List, Optional
from app.models.entities import FieldTrialObservation, FieldTrialPlot
from app.schemas.field_trials import TreatmentAnalysisOut, TreatmentComparisonRow


def analyze_trial_treatments(
    plots: List[FieldTrialPlot],
    observations: List[FieldTrialObservation],
) -> TreatmentAnalysisOut:
    """
    Compare control vs treatment groups using recorded observations.
    Calculates Abbott's % Efficacy ONLY when a valid control baseline
    (disease_severity_pct > 0) exists. Clearly flags missing data and
    incomparable trial conditions.
    """
    plot_map: Dict[str, FieldTrialPlot] = {p.id: p for p in plots}
    missing_flags: List[str] = []
    incomparable: List[str] = []

    if not plots:
        missing_flags.append("No plots or treatment groups have been defined for this trial.")
    if not observations:
        missing_flags.append("No field observations have been recorded yet.")

    control_plots = [p for p in plots if p.group_type == "control"]
    treatment_plots = [p for p in plots if p.group_type == "treatment"]

    if plots and not control_plots:
        missing_flags.append("No untreated control group defined; baseline efficacy cannot be calculated.")
    if plots and not treatment_plots:
        missing_flags.append("No treatment group defined.")

    # Group observations by (group_type, treatment_name, dosage)
    grouped_obs: Dict[tuple, List[FieldTrialObservation]] = {}
    unassigned_count = 0
    for obs in observations:
        plot = plot_map.get(obs.plot_id) if obs.plot_id else None
        if plot is None:
            unassigned_count += 1
            continue
        key = (plot.group_type, plot.treatment_name, plot.dosage or "")
        grouped_obs.setdefault(key, []).append(obs)

    if unassigned_count > 0:
        incomparable.append(
            f"{unassigned_count} observation(s) are not linked to a plot/treatment group and are excluded from group means."
        )

    # Check date comparability between control and treatment
    control_dates = {
        o.observation_date
        for (g, _, _), obs_list in grouped_obs.items()
        if g == "control"
        for o in obs_list
    }
    treatment_dates = {
        o.observation_date
        for (g, _, _), obs_list in grouped_obs.items()
        if g == "treatment"
        for o in obs_list
    }
    if control_dates and treatment_dates and control_dates != treatment_dates:
        incomparable.append(
            f"Observation dates differ between control ({', '.join(sorted(control_dates))}) "
            f"and treatment ({', '.join(sorted(treatment_dates))}); comparisons may be affected by weather/growth stage differences."
        )

    def mean_val(vals: List[Optional[float]]) -> Optional[float]:
        clean = [float(v) for v in vals if v is not None]
        if not clean:
            return None
        return round(sum(clean) / len(clean), 2)

    # Compute control baseline
    control_obs = [
        o
        for (g, _, _), obs_list in grouped_obs.items()
        if g == "control"
        for o in obs_list
    ]
    ctrl_severity = mean_val([o.disease_severity_pct for o in control_obs])
    ctrl_yield = mean_val([o.yield_kg_ha for o in control_obs])

    has_valid_baseline = ctrl_severity is not None and ctrl_severity > 0
    if control_plots and not control_obs:
        missing_flags.append("Control plots exist, but no observations have been recorded for the control group.")
    elif control_obs and not has_valid_baseline:
        missing_flags.append(
            "Control disease severity is missing or 0%; Abbott's % efficacy cannot be computed."
        )

    if any(o.yield_kg_ha is None for o in observations) and observations:
        missing_flags.append("Yield (kg/ha) is missing in one or more observations.")

    comparisons: List[TreatmentComparisonRow] = []

    # Ensure every defined group appears even if 0 observations
    seen_keys = set(grouped_obs.keys())
    for p in plots:
        k = (p.group_type, p.treatment_name, p.dosage or "")
        if k not in seen_keys:
            grouped_obs[k] = []
            seen_keys.add(k)

    for (g_type, t_name, dosage), obs_list in sorted(
        grouped_obs.items(), key=lambda x: (0 if x[0][0] == "control" else 1, x[0][1])
    ):
        m_sev = mean_val([o.disease_severity_pct for o in obs_list])
        m_pest = mean_val([o.pest_incidence_pct for o in obs_list])
        m_yield = mean_val([o.yield_kg_ha for o in obs_list])

        abbotts: Optional[float] = None
        yield_gain: Optional[float] = None
        note = "Baseline control group." if g_type == "control" else ""

        if g_type == "treatment":
            if not obs_list:
                note = "No observations recorded for this treatment group."
            elif not has_valid_baseline:
                note = "Efficacy not calculated: missing valid control disease severity baseline."
            elif m_sev is None:
                note = "Efficacy not calculated: missing treatment disease severity."
            else:
                abbotts = round(((ctrl_severity - m_sev) / ctrl_severity) * 100.0, 2)
                note = "Abbott's formula: ((Control - Treatment) / Control) * 100."

            if m_yield is not None and ctrl_yield is not None and ctrl_yield > 0:
                yield_gain = round(((m_yield - ctrl_yield) / ctrl_yield) * 100.0, 2)

        comparisons.append(
            TreatmentComparisonRow(
                group_name=t_name,
                group_type=g_type,
                dosage=dosage or None,
                observation_count=len(obs_list),
                mean_disease_severity_pct=m_sev,
                mean_pest_incidence_pct=m_pest,
                mean_yield_kg_ha=m_yield,
                abbotts_efficacy_pct=abbotts,
                yield_gain_pct=yield_gain,
                calculation_note=note,
            )
        )

    return TreatmentAnalysisOut(
        efficacy_method="Abbott's Formula ((C - T) / C * 100)",
        has_valid_baseline=has_valid_baseline,
        comparisons=comparisons,
        missing_data_flags=missing_flags,
        incomparable_conditions=incomparable,
    )
