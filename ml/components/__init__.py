"""Register each training and prediction key against a shared component specification."""
from ml.components.cpu import CPU
from ml.components.gpu import GPU
from ml.components.ram import RAM, RAM_BRAND
from ml.components.motherboard import BOARD
from ml.components.ssd import DRIVES

COMPONENTS = {BOARD.name: BOARD, CPU.name: CPU, GPU.name: GPU, RAM.name: RAM, RAM_BRAND.name: RAM_BRAND,
              **{spec.name: spec for spec in DRIVES}}
