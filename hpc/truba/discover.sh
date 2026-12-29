#!/bin/bash
set -uo pipefail
# Read-only cluster inventory. Run on a login node; no numerical calculation.
date -u +%FT%TZ
hostname
id -un
sinfo -o '%P %a %l %D %c %m %f %G'
scontrol show partition
sacctmgr -nP show assoc where user="$USER" format=Cluster,Account,User,Partition,QOS,MaxJobs,MaxSubmit,MaxTRES,GrpTRES,GrpTRESMins
module avail 2>&1
command -v apptainer
apptainer --version
df -h /arf/home/"$USER" /arf/scratch/"$USER"
command -v lfs >/dev/null && lfs quota -u "$USER" /arf
echo 'Inspect portal allocation/core-hour limits as well; sacctmgr visibility may be restricted.'
