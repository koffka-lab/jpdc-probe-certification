# Public data attribution and reuse boundary

Prepared subsets are included for reproducibility with source identifiers and hashes. The original providers retain their rights and license terms. No ownership of their images or observations is claimed. Raw archive redistributions are omitted. Figures in this manuscript are newly generated plots of this study's results, not copied publisher figures.

- CIFAR-10: Alex Krizhevsky, Vinod Nair and Geoffrey Hinton; https://www.cs.toronto.edu/~kriz/cifar.html . Source mirror and immutable revision are recorded in data/vision_raw/manifest.json. Official test images are retained.
- Fashion-MNIST: Han Xiao, Kashif Rasul and Roland Vollgraf, Zalando Research; https://github.com/zalandoresearch/fashion-mnist . Original dataset repository uses the MIT license. Official test images are retained.
- FEMNIST: LEAF benchmark derived from NIST handwriting data; versioned Flower mirror https://huggingface.co/datasets/flwrlabs/femnist . The mirror identifies its license in the source dataset card. Selected writers and original row identities are recorded in data/vision/provenance.json. Natural writers are preserved; the study does not claim universal writer-population inference.
- HAR: Reyes-Ortiz, Anguita, Ghio, Oneto and Parra; UCI DOI 10.24432/C54S4K.
- Spambase: Hopkins, Reeber, Forman and Suermondt; UCI DOI 10.24432/C53G6X.
- Statlog Shuttle: UCI DOI 10.24432/C5WS31.
- Sensorless Drive Diagnosis: Marcin Bator; UCI DOI 10.24432/C5VP5F.

UCI pages provide dataset-specific reuse terms. Download manifests contain exact source URLs and SHA-256 hashes for the files used. The feature split/PCA and image split/writer code is included. All four feature datasets use synthetic label-shard clients; only FEMNIST uses naturally identified clients in this study. Training, development, unused root and test roles are distinct; exact image hashes do not overlap between roles. No claim of near-duplicate removal is made.
