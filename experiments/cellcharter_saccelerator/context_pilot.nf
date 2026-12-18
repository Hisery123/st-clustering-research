nextflow.enable.dsl=2

// Missing-context development pilot, no scVI retraining. Same sklearn GMM
// backend as prior fixed_1e-6 control; reference truth used only in score.
params.root = '/mnt/d/paper/SACCELERATOR'
params.data = '/mnt/d/paper/SACCELERATOR_data/pilot_v1'
params.dataset = 'osmfish_Ssp'
params.sample = 'osmFISH_SScortex_mouse_all_cells'
params.k = 11
params.seed = 2023
params.pred_dir = "${params.data}/${params.dataset}/${params.sample}/CellCharter/config_default_win032_nf/cluster_${params.k}"
params.python = '/mnt/d/paper/CellCharter_reproduction/env_cellcharter/python.exe'
params.out = "${params.data}/_candidates/osmfish_k11_context_v1"

process fitContext {
    tag "$variant"
    cpus 1
    maxForks 1
    stageInMode 'copy'
    publishDir { "${params.out}/${variant}" }, mode: 'copy', overwrite: false

    input:
    tuple val(variant), path(embedding), path(coordinates), path(context_script), path(fit_script)

    output:
    tuple val(variant), path('domains.tsv'), path('fit_summary.tsv'), path('component_summary.tsv'), path('context_summary.tsv'), path('embedding_completed.tsv')

    script:
    """
    "${params.python}" "\$(wslpath -w "${context_script}")" \
      --embedding "\$(wslpath -w "${embedding}")" \
      --coordinates "\$(wslpath -w "${coordinates}")" \
      --variant "${variant}" --latent-dim 10 --out "\$(wslpath -w .)"
    "${params.python}" "\$(wslpath -w "${fit_script}")" \
      --embedding "\$(wslpath -w embedding_completed.tsv)" \
      --variant fixed_1e-6 --k ${params.k} --seed ${params.seed} \
      --out "\$(wslpath -w .)"
    """
}

process scoreContext {
    tag "$variant"
    cpus 1
    maxForks 1
    stageInMode 'copy'
    publishDir { "${params.out}/${variant}/ARI" }, mode: 'copy', overwrite: false

    input:
    tuple val(variant), path(prediction), path(truth), path(metric_script), path(prep_script)

    output:
    tuple val(variant), path('results.txt'), path('coverage.tsv')

    script:
    """
    "${params.python}" "\$(wslpath -w "${prep_script}")" \
      --truth "\$(wslpath -w "${truth}")" --truth-column Region \
      --predictions "\$(wslpath -w "${prediction}")" \
      --out "\$(wslpath -w labels_ari.tsv)" \
      --coverage "\$(wslpath -w coverage.tsv)"
    "${params.python}" "\$(wslpath -w "${metric_script}")" \
      -l "\$(wslpath -w "${prediction}")" \
      -g "\$(wslpath -w labels_ari.tsv)" \
      -o "\$(wslpath -w results.txt)"
    """
}

workflow {
    def sampleDir = file("${params.data}/${params.dataset}/${params.sample}", checkIfExists: true)
    def emb = file("${params.pred_dir}/embedding.tsv", checkIfExists: true)
    def coords = file("${sampleDir}/qc/coordinates.tsv", checkIfExists: true)
    def completion = file("${projectDir}/complete_context_pilot.py", checkIfExists: true)
    def fit = file("${projectDir}/gmm_ridge_pilot.py", checkIfExists: true)
    def truth = file("${sampleDir}/labels.tsv", checkIfExists: true)
    def metric = file("${params.root}/metric/ARI/ARI.py", checkIfExists: true)
    def prep = file("${projectDir}/prepare_ari_labels.py", checkIfExists: true)

    fitContext(Channel.of('zero_control', 'self_fallback', 'coordinate_share')
        .map { v -> tuple(v, emb, coords, completion, fit) })
    scoreContext(fitContext.out.map { v, prediction, fit_info, components, context_info, transformed -> tuple(v, prediction, truth, metric, prep) })
    scoreContext.out.view { v, score, coverage ->
        "${v} | Official ARI: ${score.text.trim()}\n${coverage.text.trim()}"
    }
}
