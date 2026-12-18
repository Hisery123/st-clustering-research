nextflow.enable.dsl=2

// Single-sample orchestration adapter, not a new method or benchmark.
// Upstream SACCELERATOR 559325a4b5335a7c2d08a52f50109717aa2379cb:
// workflows/03_methods.smk: method_with_config, CellCharter_optargs.json.
// The official algorithm/config and already-produced QC files are unchanged.
// Windows CellCharter 0.3.2 is a temporary version-adapted runtime;
// Linux Nextflow trace RSS does not measure Windows child memory reliably.

params.root = '/mnt/d/paper/SACCELERATOR'
params.data = '/mnt/d/paper/SACCELERATOR_data/pilot_v1'
params.dataset = 'osmfish_Ssp'
params.sample = 'osmFISH_SScortex_mouse_all_cells'
params.k = 12
params.seed = 2023
params.out = "${params.data}/${params.dataset}/${params.sample}/CellCharter/config_default_win032_nf/cluster_${params.k}"

process runCellCharter {
    tag "${params.dataset}:${params.sample}"
    cpus 4
    maxForks 1
    stageInMode 'copy'
    publishDir params.out, mode: 'copy', overwrite: false

    input:
    tuple path(coordinates), path(counts), path(features), path(observations), path(config), path(adapter), val(technology)

    output:
    path 'domains.tsv'
    path 'embedding.tsv'

    script:
    """
    ulimit -s unlimited
    python3 "${adapter}" \
        -c "${coordinates}" \
        -m "${counts}" \
        -f "${features}" \
        -o "${observations}" \
        -d . \
        --n_clusters ${params.k} \
        --technology "${technology}" \
        --seed ${params.seed} \
        --config "${config}"
    """
}

workflow {
    def datasetDir = file("${params.data}/${params.dataset}", checkIfExists: true)
    def qc = file("${datasetDir}/${params.sample}/qc", checkIfExists: true)
    def meta = new groovy.json.JsonSlurper().parse(file("${datasetDir}/experiment.json", checkIfExists: true).toFile())
    if (!meta.technology) {
        error 'Dataset technology missing from experiment.json'
    }
    runCellCharter(Channel.of(tuple(
        file("${qc}/coordinates.tsv", checkIfExists: true),
        file("${qc}/counts.mtx", checkIfExists: true),
        file("${qc}/features.tsv", checkIfExists: true),
        file("${qc}/observations.tsv", checkIfExists: true),
        file("${params.root}/method/CellCharter/config/config_default.json", checkIfExists: true),
        file("${projectDir}/run_cellcharter_windows.py", checkIfExists: true),
        meta.technology.toString()
    )))
}
