#!/usr/bin/env bash
# Formal timing; run with no other job of ours on the machine.
P=D:/tools/venv_official/Scripts/python; O=D:/dl_eff/off
J=$($P -c "
import json
S=[('m1','Zhuang-ABCA-1.141'),('m4','Zhuang-ABCA-4.001'),('m3','Zhuang-ABCA-3.016'),('m3','Zhuang-ABCA-3.004')]
print(json.dumps([[d,s,m,p] for d,s in S for m,p in (('lmsd',{}),('rasp',{}),('rasp',{'knn':400,'beta':0}),('jspca',{'dims':30}))]))"); $P scale_ladder.py --jobs "$J" --rep 3 --out $O/timing
L=$($P -c "import json;print(json.dumps([[f'joint{k}k',f'joint{k}k','lmsd',{}] for k in (125,250,500,1000,2000)]))"); $P scale_ladder.py --jobs "$L" --rep 3 --out $O/timing
R=$($P -c "import json;print(json.dumps([[f'joint{k}k',f'joint{k}k',m,p] for m,p in (('rasp',{'knn':400,'beta':0}),('jspca',{'dims':30}),('banksy',{'lam':.95,'k_geom':50})) for k in (125,250,500,1000,2000)]))"); $P scale_ladder.py --jobs "$R" --out $O/timing
B=$($P -c "
import json
S=[('m1','Zhuang-ABCA-1.141'),('m4','Zhuang-ABCA-4.001'),('m3','Zhuang-ABCA-3.016'),('m3','Zhuang-ABCA-3.004')]
print(json.dumps([[d,s,'banksy',p] for d,s in S for p in ({},{'lam':.95,'k_geom':50})]))"); $P scale_ladder.py --jobs "$B" --rep 2 --out $O/timing
sleep 5; [ -s $O/whole_m3.npz ] || $P whole_animal.py --data D:/dl_eff/abca/m3.npz --K 25 --scan 10,15,20,25,30,35,40 --out $O/whole_m3.npz > $O/whole_m3.txt 2>&1
z(){ for i in $2; do printf "Zhuang-ABCA-$1.0$i,"; done | sed 's/,$//'; }
[ -e $O/head2.done ] || $P ablate_head.py --data D:/dl_eff/abca/m2.npz --sections $(z 2 "04 10 17 22 30 36 44 49 55 61") --out $O/head2.tsv > $O/head2.txt 2>&1 && touch $O/head2.done
[ -e $O/head3.done ] || $P ablate_head.py --data D:/dl_eff/abca/m3.npz --sections $(z 3 "01 04 06 09 12 16 19 22") --out $O/head3.tsv > $O/head3.txt 2>&1 && touch $O/head3.done
Q=$($P -c "
import json
S=[('m1','Zhuang-ABCA-1.141'),('m4','Zhuang-ABCA-4.001'),('m3','Zhuang-ABCA-3.016'),('m3','Zhuang-ABCA-3.004')]
q={'ratio':4,'knn':30}
print(json.dumps([[d,s,'spatialleiden',p] for d,s in S for p in (q,{})]+[[f'joint{k}k',f'joint{k}k','spatialleiden',q] for k in (125,250,500,1000,2000)]))"); $P scale_ladder.py --jobs "$Q" --out $O/timing
