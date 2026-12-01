# Method: accelerators in use along the Fig. 7 curve

Script `analysis.py` reads `artifact/analyses/findings-curves/results.json` (`fig6b_series`, the curve drawn in Fig. 7) and `artifact/analyses/endpoints/results.json` (`table2_rows` for the curve's trays, accelerators and rated kW; three all-point counts).

## Measure
Accelerators in pools = sum over the declared partition 'prefill AxB | decode CxD' of pools x accelerators per pool. The script asserts this equals trays in use x accelerators per tray on every point. Points below provisioned = points whose accelerators in pools are fewer than the provisioned accelerators that the rated kW covers.

## Keys
`fig7_curve_points`, `fig7_provisioned_accelerators`, `fig7_rated_kw`, `fig7_points_below_provisioned`, `fig7_min_in_pools`, `fig7_top3_throughput_points_in_pools`, and three counts copied from the endpoints unit over all v1.0 points (`all_v10_nodes_used_declared_points`, `all_v10_nodes_used_below_provisioned_points`, `all_v10_curves_nodes_used_varies`).

## Caveats
Declared settings, not measured utilization. The rules count only the engaged trays in each point's rating (a point that declares no node count takes the full provisioned rating), and the per-rated-kW comparison scales each point's rating by the nodes it declares; an idle provisioned tray may still draw power that no rating records.
