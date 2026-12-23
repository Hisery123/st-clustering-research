// STOPPED 2026-12-24: EAA failed the osmFISH prescreen (INNOVATION_PROPOSAL_20261224.md).
// Known defect: scoring reads publishDir, which may still be copying. Do not run.
nextflow.enable.dsl=2

// Edge-aware aggregation pilot (EAA-1). No scVI retraining: re-uses the frozen
// official CellCharter embedding of one dataset; reference labels are read only by
// scoreEdgeAware. Same layout/environment as context_pilot.nf.
params.root = '/mnt/d/paper/SACCELERATOR'
params.data = '/mnt/d/paper/SACCELERATOR_data/pilot_v1'
params.dataset = 'osmfish_Ssp'
params.sample = 'osmFISH_SScortex_mouse_all_cells'
params.k = 11
params.seeds = '2023,2024,2025,2026,2027'
params.truth_column = 'Region'
params.pred_dir = "${params.data}/${params.dataset}/${params.sample}/CellCharter/config_default_win032_nf/cluster_${params.k}"
params.python = '/mnt/d/paper/CellCharter_reproduction/env_cellcharter/python.exe'
params.out = "${params.data}/_candidates/${params.dataset}_k${params.k}_edge_aware_v1"

process fitEdgeAware {
    tag "$variant"
    cpus 1
    maxForks 1
    stageInMode 'copy'
    publishDir { "${params.out}/runs/${variant}" }, mode: 'copy', overwrite: false

    input:
    tuple val(variant), path(embedding), path(coordinates), path(script)

    output:
    tuple val(variant), path('domains_seed*.tsv'), path('fit_summary.tsv'), path('aggregation_summary.json')

    script:
    """
    "${params.python}" "\$(wslpath -w "${script}")" \
      --embedding "\$(wslpath -w "${embedding}")" \
      --coordinates "\$(wslpath -w "${coordinates}")" \
      --variant "${variant}" --k ${params.k} --seeds ${params.seeds} \
      --out "\$(wslpath -w .)"
    """
}

process scoreEdgeAware {
    cpus 1
    stageInMode 'copy'
    publishDir "${params.out}/score", mode: 'copy', overwrite: false

    input:
    val(done)
    tuple path(coordinates), path(truth), path(metric_script), path(prep_script), path(fit_script), path(score_script)

    output:
    path 'metrics_summary.tsv'
    path 'metrics_by_seed.tsv'
    path 'evaluation_masks.tsv'

    script:
    """
    "${params.python}" "\$(wslpath -w "${score_script}")" \
      --runs "\$(wslpath -w "${params.out}/runs")" \
      --coordinates "\$(wslpath -w "${coordinates}")" \
      --truth "\$(wslpath -w "${truth}")" --truth-column ${params.truth_column} \
      --metric-script "\$(wslpath -w "${metric_script}")" \
      --prep-script "\$(wslpath -w "${prep_script}")" \
      --out "\$(wslpath -w .)"
    """
}

workflow {
    def sampleDir = file("${params.data}/${params.dataset}/${params.sample}", checkIfExists: true)
    def emb = file("${params.pred_dir}/embedding.tsv", checkIfExists: true)
    def coords = file("${sampleDir}/qc/coordinates.tsv", checkIfExists: true)
    def script = file("${projectDir}/edge_aware_aggregation_pilot.py", checkIfExists: true)
    def scorer = file("${projectDir}/score_edge_aware_pilot.py", checkIfExists: true)

    fitEdgeAware(Channel.of('mean_replica', 'mean_var', 'edge_aware', 'random_weight')
        .map { v -> tuple(v, emb, coords, script) })
    scoreEdgeAware(fitEdgeAware.out.collect(),
        tuple(coords, file("${sampleDir}/labels.tsv", checkIfExists: true),
              file("${params.root}/metric/ARI/ARI.py", checkIfExists: true),
              file("${projectDir}/prepare_ari_labels.py", checkIfExists: true),
              script, scorer))
    scoreEdgeAware.out[0].view { f -> "EAA-1 summary\n" + f.text }
}
