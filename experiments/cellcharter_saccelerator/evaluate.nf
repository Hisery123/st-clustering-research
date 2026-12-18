nextflow.enable.dsl=2

// Evaluate existing predictions without training. Official SACCELERATOR ARI.py
// is used unchanged, with the working Windows Python runtime for the pilot.
// The upstream ARI environment pins pandas/scikit-learn; this pilot reuses
// the installed Windows dependencies and does not claim exact env parity.
params.root = '/mnt/d/paper/SACCELERATOR'
params.data = '/mnt/d/paper/SACCELERATOR_data/pilot_v1'
params.dataset = 'osmfish_Ssp'
params.sample = 'osmFISH_SScortex_mouse_all_cells'
params.k = 12
params.pred_dir = "${params.data}/${params.dataset}/${params.sample}/CellCharter/config_default_win032_nf/cluster_${params.k}"
params.python = '/mnt/d/paper/CellCharter_reproduction/env_cellcharter/python.exe'

process runARI {
    tag "${params.dataset}:${params.sample}"
    cpus 1
    stageInMode 'copy'
    publishDir "${params.pred_dir}/ARI", mode: 'copy', overwrite: false

    input:
    tuple path(predictions), path(truth), path(metric_script)

    output:
    path 'results.txt'

    script:
    """
    "${params.python}" "\$(wslpath -w "${metric_script}")" \
      -l "\$(wslpath -w "${predictions}")" \
      -g "\$(wslpath -w "${truth}")" \
      -o "\$(wslpath -w results.txt)"
    cat results.txt
    """
}

workflow {
    def sampleDir = file("${params.data}/${params.dataset}/${params.sample}", checkIfExists: true)
    runARI(Channel.of(tuple(
        file("${params.pred_dir}/domains.tsv", checkIfExists: true),
        file("${sampleDir}/labels.tsv", checkIfExists: true),
        file("${params.root}/metric/ARI/ARI.py", checkIfExists: true)
    )))
    runARI.out.view { p -> "Official ARI: ${p.text.trim()}" }
}
