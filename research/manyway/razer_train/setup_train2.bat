@echo off
rem Many-way theory: setup of the training tools, second attempt (theory chat, 28 December 2026).
rem The first attempt found Python 3.14, which PyTorch's graphics-card builds for this computer's driver do not support.
rem This installs Python 3.12 for this user through the Python install manager (py install 3.12), makes a private
rem environment in this folder (venv312) and installs PyTorch built for CUDA 11.8, which the present NVIDIA driver can run.
rem Nothing else is changed. Progress goes to setup2_log.txt, the result to setup2_result.txt.
if not defined MW_MIN (set MW_MIN=1 & start "many-way setup" /min cmd /c "%~f0" & exit /b)
cd /d "%~dp0"
echo started %date% %time% > setup2_log.txt
py list >> setup2_log.txt 2>&1
py install 3.12 >> setup2_log.txt 2>&1
py -V:3.12 --version >> setup2_log.txt 2>&1
if not exist venv312\Scripts\python.exe py -V:3.12 -m venv venv312 >> setup2_log.txt 2>&1
if not exist venv312\Scripts\python.exe py -3.12 -m venv venv312 >> setup2_log.txt 2>&1
if not exist venv312\Scripts\python.exe (
  echo FAILED: could not make the Python 3.12 environment > setup2_result.txt
  echo finished %date% %time% >> setup2_log.txt
  exit /b 1
)
venv312\Scripts\python.exe -m pip install --upgrade pip >> setup2_log.txt 2>&1
venv312\Scripts\python.exe -m pip install numpy >> setup2_log.txt 2>&1
venv312\Scripts\python.exe -m pip install torch --index-url https://download.pytorch.org/whl/cu118 >> setup2_log.txt 2>&1
venv312\Scripts\python.exe -c "import sys,torch,numpy;print('python',sys.version.split()[0]);print('torch',torch.__version__);print('numpy',numpy.__version__);print('cuda',torch.cuda.is_available());print('gpu',torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'none');x=torch.randn(2000,2000,device='cuda' if torch.cuda.is_available() else 'cpu');print('matmul ok',float((x@x).abs().mean())>0)" > setup2_result.txt 2>&1
echo finished %date% %time% >> setup2_log.txt
