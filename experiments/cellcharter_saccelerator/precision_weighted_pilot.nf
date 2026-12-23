nextflow.enable.dsl=2
// PWA-1 development pilot. 4 short scVI fits (native + 3 synthetic depth-heterogeneity
// replicates), then 4 variants x 20 GMM seeds. Files are passed between tasks directly.
params.data = '/mnt/d/paper/SACCELERATOR_data/pilot_v1'
params.dataset = 'osmfish_Ssp'
params.sample = 'osmFISH_SScortex_mouse_all_cells'
params.k = 11
params.python = '/mnt/d/paper/CellCharter_reproduction/env_cellcharter/python.exe'
params.out = "${params.data}/_candidates/${params.dataset}_k${params.k}_precision_v1"

process trainLatent {
    tag "thin$thin"
    maxForks 1
    stageInMode 'copy'
    publishDir { "${params.out}/latent_thin${thin}" }, mode: 'copy', overwrite: false
    input:
    tuple val(thin), path(counts), path(obs), path(features), path(coords), path(scripts)
    output:
    tuple val(thin), path('latent.npz')
    script:
    """
    "${params.python}" precision_weighted_pilot.py train --thin ${thin} --matrix ${counts} \
      --observations ${obs} --features ${features} --coordinates ${coords}
    """
}

process fitVariant {
    tag "thin$thin $variant"
    maxForks 4
    stageInMode 'copy'
    input:
    tuple val(thin), path(latent), val(variant), path(scripts)
    output:
    path "labels__*.tsv", emit: labels
    stdout emit: info
    script:
    """
    "${params.python}" precision_weighted_pilot.py fit --thin ${thin} --variant ${variant} --latent ${latent} --k ${params.k}
    """
}

process scoreAll {
    stageInMode 'copy'
    publishDir params.out, mode: 'copy', overwrite: false
    input:
    path labels
    path truth
    path scripts
    output:
    path 'pwa1_summary.tsv'
    path 'pwa1_by_seed.tsv'
    stdout emit: table
    script:
    """
    "${params.python}" precision_weighted_pilot.py score --truth ${truth} --labels ${labels}
    """
}

workflow {
    def s = "${params.data}/${params.dataset}/${params.sample}"
    def scripts = [file("${projectDir}/precision_weighted_pilot.py", checkIfExists: true), file("${projectDir}/edge_aware_aggregation_pilot.py", checkIfExists: true)]
    def qc = ['counts.mtx', 'observations.tsv', 'features.tsv', 'coordinates.tsv'].collect { file("${s}/qc/${it}", checkIfExists: true) }
    trainLatent(Channel.of(0, 1, 2, 3).map { t -> tuple(t, qc[0], qc[1], qc[2], qc[3], scripts) })
    fitVariant(trainLatent.out.combine(Channel.of('mean', 'posterior_precision', 'posterior_shuffled', 'depth_precision'))
        .map { t, l, v -> tuple(t, l, v, scripts) })
    fitVariant.out.info.view { it.trim() }
    scoreAll(fitVariant.out.labels.collect(), file("${s}/labels.tsv", checkIfExists: true), scripts)
    scoreAll.out.table.view { "PWA-1 summary\n" + it }
}
