nextflow.enable.dsl=2

// A small development experiment on existing CellCharter embeddings.
// Fit processes do not receive reference labels; official ARI is separate.
params.root = '/mnt/d/paper/SACCELERATOR'
params.data = '/mnt/d/paper/SACCELERATOR_data/pilot_v1'
params.dataset = 'osmfish_Ssp'
params.sample = 'osmFISH_SScortex_mouse_all_cells'
params.k = 11
params.seed = 2023
params.pred_dir = "${params.data}/${params.dataset}/${params.sample}/CellCharter/config_default_win032_nf/cluster_${params.k}"
params.python = '/mnt/d/paper/CellCharter_reproduction/env_cellcharter/python.exe'
params.out = "${params.data}/_candidates/osmfish_k11_ridge_v1"

process fitGMM {
    tag "$variant"
    cpus 1
    maxForks 1
    stageInMode 'copy'
    publishDir { "${params.out}/${variant}" }, mode: 'copy', overwrite: false

    input:
    tuple val(variant), path(embedding), path(fit_script)

    output:
    tuple val(variant), path('domains.tsv'), path('fit_summary.tsv'), path('component_summary.tsv')

    script:
    """
    "${params.python}" "\$(wslpath -w "${fit_script}")" \
      --embedding "\$(wslpath -w "${embedding}")" \
      --variant "${variant}" --k ${params.k} --seed ${params.seed} \
      --out "\$(wslpath -w .)"
    """
}

process scoreGMM {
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
    def emb = file("${params.pred_dir}/embedding.tsv", checkIfExists: true)
    def fit = file("${projectDir}/gmm_ridge_pilot.py", checkIfExists: true)
    def truth = file("${params.data}/${params.dataset}/${params.sample}/labels.tsv", checkIfExists: true)
    def metric = file("${params.root}/metric/ARI/ARI.py", checkIfExists: true)
    def prep = file("${projectDir}/prepare_ari_labels.py", checkIfExists: true)

    fitGMM(Channel.of('fixed_1e-6', 'fixed_1e-3', 'adaptive_cap1000')
        .map { v -> tuple(v, emb, fit) })
    scoreGMM(fitGMM.out.map { v, prediction, info, components -> tuple(v, prediction, truth, metric, prep) })
    scoreGMM.out.view { v, score, coverage ->
        "${v} | Official ARI: ${score.text.trim()}\n${coverage.text.trim()}"
    }
}
