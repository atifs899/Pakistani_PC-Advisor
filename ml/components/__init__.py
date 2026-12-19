from ml.components.cpu import CPU
from ml.components.gpu import GPU
from ml.components.ram import RAM, RAM_BRAND

COMPONENTS = {CPU.name: CPU, GPU.name: GPU, RAM.name: RAM, RAM_BRAND.name: RAM_BRAND}
