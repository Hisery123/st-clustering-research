nextflow.enable.dsl=2

// One trained GMM, four missing-cell inference rules. No ref labels in fitting.
params.root = '/mnt/d/paper/SACCELERATOR'
params.data = '/mnt/d/paper/SACCELERATOR_data/pilot_v1'
params.dataset = 'osmfish_Ssp'
params.sample = 'osmFISH_SScortex_mouse_all_cells'
params.k = 11
params.seed = 2023
params.pred_dir = "${params.data}/${params.dataset}/${params.sample}/CellCharter/config_default_win032_nf/cluster_${params.k}"
params.python = '/mnt/d/paper/CellCharter_reproduction/env_cellcharter/python.exe'
params.out = "${params.data}/_candidates/osmfish_k11_two_stage_v1"

process fitTwoStage {
    tag "$params.dataset"
    cpus 1
    maxForks 1
    stageInMode 'copy'
    publishDir params.out, mode: 'copy', overwrite: false

    input:
    tuple path(embedding), path(coordinates), path(fit_script), path(completion)

    output:
    tuple path('predictions'), path('context_mask.tsv'), path('fit_summary.tsv'), path('inference_summary.tsv')

    script:
    """
    "${params.python}" "\$(wslpath -w "${fit_script}")" \
      --embedding "\$(wslpath -w "${embedding}")" \
      --coordinates "\$(wslpath -w "${coordinates}")" \
      --latent-dim 10 --k ${params.k} --seed ${params.seed} \
      --out "\$(wslpath -w .)"
    """
}

process scoreTwoStage {
    tag "$params.dataset"
    cpus 1
    maxForks 1
    stageInMode 'copy'
    publishDir params.out, mode: 'copy', overwrite: false

    input:
    tuple path(predictions), path(mask), path(fit_info), path(infer_info), path(truth), path(metric_script), path(prep_script), path(score_script)

    output:
    path 'metrics'
    path 'metrics_summary.tsv'
    path 'run_summary.txt', emit: report

    script:
    """
    "${params.python}" "\$(wslpath -w "${score_script}")" \
      --predictions "\$(wslpath -w "${predictions}")" \
      --mask "\$(wslpath -w "${mask}")" \
      --truth "\$(wslpath -w "${truth}")" --truth-column Region \
      --metric-script "\$(wslpath -w "${metric_script}")" \
      --prep-script "\$(wslpath -w "${prep_script}")" \
      --out "\$(wslpath -w .)"
    (
      echo '=== Fit summary ==='
      cat "${fit_info}"
      echo '=== Inference summary ==='
      cat "${infer_info}"
      echo '=== Official and subgroup ARI ==='
      cat metrics_summary.tsv
    ) > run_summary.txt
    """
}

workflow {
    def sampleDir = file("${params.data}/${params.dataset}/${params.sample}", checkIfExists: true)
    def embedding = file("${params.pred_dir}/embedding.tsv", checkIfExists: true)
    def coordinates = file("${sampleDir}/qc/coordinates.tsv", checkIfExists: true)
    def fit = file("${projectDir}/two_stage_context_pilot.py", checkIfExists: true)
    def completion = file("${projectDir}/complete_context_pilot.py", checkIfExists: true)
    def truth = file("${sampleDir}/labels.tsv", checkIfExists: true)
    def metric = file("${params.root}/metric/ARI/ARI.py", checkIfExists: true)
    def prep = file("${projectDir}/prepare_ari_labels.py", checkIfExists: true)
    def score = file("${projectDir}/score_two_stage_pilot.py", checkIfExists: true)

    fitTwoStage(Channel.of(tuple(embedding, coordinates, fit, completion)))
    scoreTwoStage(fitTwoStage.out.map { prediction, mask, fit_info, infer_info ->
        tuple(prediction, mask, fit_info, infer_info, truth, metric, prep, score)
    })
    scoreTwoStage.out.report.view { p -> p.text.trim() }
}
