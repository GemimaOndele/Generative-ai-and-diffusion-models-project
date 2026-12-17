"""Reproducible, synthetic multimodal classification lab.

Not patient data, actual equipment thresholds, or a clinical prediction system.
Training and held-out examples are generated with disjoint seeds. Models fit
separately for each modality. Grey is reserved for missing/invalid observations.
"""
import base64
import csv
import hashlib
import io
import json
import math
import random
import struct
import wave
import zlib
from functools import lru_cache

MODALITIES=("measurements","series","audio","image","video_frames","logs","text")
LABELS=("green","orange","red")
TRAIN_N=18
TEST_N=6
SIZE=48

def sha(raw):return hashlib.sha256(raw).hexdigest()

def _png(pixels):
    def chunk(t,v):return struct.pack(">I",len(v))+t+v+struct.pack(">I",zlib.crc32(t+v)&0xffffffff)
    rows=b"".join(b"\0"+pixels[i:i+SIZE*3] for i in range(0,len(pixels),SIZE*3))
    return b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",SIZE,SIZE,8,2,0,0,0))+chunk(b"IDAT",zlib.compress(rows))+chunk(b"IEND",b"")

def _frame(rng,severity,tick=0,family_variant=0):
    # Original schematic of a fictitious instrument, not a medical photograph.
    x0=8+rng.randint(-2,2);y0=7+rng.randint(-1,1)
    defect=0 if severity<.25 else int(2+severity*11)
    pixels=bytearray()
    for y in range(SIZE):
        for x in range(SIZE):
            noise=rng.randint(-8,8)
            rgb=(215,224,230)
            if x0<=x<x0+32 and y0<=y<y0+33:
                rgb=(104+family_variant*3,131-family_variant*2,144)
            if x0+4<=x<x0+28 and y0+4<=y<y0+14:
                rgb=(26,72,83)
                if abs(y-(y0+8+int(2*math.sin((x+tick)/4))))<=1:
                    rgb=(96,211,170)
            if x0+5<=x<x0+5+defect and y0+19<=y<y0+19+defect:
                rgb=(181,55,47)
            if y>=y0+33 and y<y0+36 and x0+4<=x<x0+28:rgb=(62,79,91)
            # All palette components are in [26,230]; noise is bounded to ±8.
            pixels.extend((rgb[0]+noise,rgb[1]+noise,rgb[2]+noise))
    return bytes(pixels)

def synthetic_defect_box(pixels):
    points=[(i//3%SIZE,i//3//SIZE) for i in range(0,len(pixels),3) if pixels[i]>120 and pixels[i]>1.7*pixels[i+1] and pixels[i]>1.7*pixels[i+2]]
    if not points:return None
    xs,ys=zip(*points)
    return {"x":min(xs),"y":min(ys),"width":max(xs)-min(xs)+1,"height":max(ys)-min(ys)+1,"image_size":SIZE,"method":"synthetic_red_pixel_segmentation","scope":"generated_schematic_only"}

def _features_image(pixels):
    red=sum(pixels[i]>120 and pixels[i]>1.7*pixels[i+1] and pixels[i]>1.7*pixels[i+2] for i in range(0,len(pixels),3))
    return [red/(SIZE*SIZE),sum(pixels[::3])/(SIZE*SIZE*255)]

def _measurements(rng,severity):
    # Dimensionless generated normalized readings; never manufacturer limits.
    return [max(0,min(1.5,.20+.72*severity+rng.gauss(0,.075))),
            max(0,min(1.5,.18+.66*severity+rng.gauss(0,.08))),
            max(0,min(1.5,.15+.70*severity+rng.gauss(0,.07)))]

def sample(modality,label,split,index,*,scenario=None):
    if modality not in MODALITIES or label not in LABELS or split not in ("train","test"):
        raise ValueError("invalid sample")
    count=TRAIN_N if split=="train" else TEST_N
    if type(index) is not int or not 0<=index<count:raise ValueError("invalid index")
    i=LABELS.index(label)
    seed=1000000*(1 if split=="train" else 2)+10000*MODALITIES.index(modality)+100*i+index
    rng=random.Random(seed)
    severity=[.14,.48,.85][i]+rng.uniform(-.13,.13)
    family_variant=0
    localization=None
    if scenario is not None:
        seed=scenario["seed"]+10000*MODALITIES.index(modality)
        rng=random.Random(seed)
        severity=scenario["severity"]
        family_variant=scenario["device_index"]
    if modality=="measurements":
        v=_measurements(rng,severity)
        obj=dict(temperature_index=v[0],vibration_index=v[1],load_index=v[2])
        raw=json.dumps(obj,sort_keys=True).encode();f=list(obj.values());mime="application/json"
    elif modality=="series":
        vals=[max(0,.15+.65*severity+(severity-.1)*t/40+rng.gauss(0,.09)) for t in range(16)]
        raw=("tick,value\n"+"\n".join(f"{n},{x:.6f}" for n,x in enumerate(vals))).encode()
        f=[sum(vals)/len(vals),max(vals),sum(vals[-4:])/4-sum(vals[:4])/4];mime="text/csv"
    elif modality=="audio":
        rate=8000;frames=[]
        # Synthetic mechanical hum with increasing irregular noise/harmonics.
        for n in range(1600):
            t=n/rate
            v=900*math.sin(2*math.pi*(220+family_variant*12)*t)+(150+3600*severity)*math.sin(2*math.pi*(680+family_variant*20)*t)+rng.gauss(0,150+800*severity)
            frames.append(int(max(-32768,min(32767,v))))
        buf=io.BytesIO()
        with wave.open(buf,"wb") as w:
            w.setparams((1,2,rate,0,"NONE","not compressed"))
            w.writeframes(struct.pack("<"+"h"*len(frames),*frames))
        raw=buf.getvalue();f=[math.sqrt(sum(x*x for x in frames)/len(frames))/32768,sum(a*b<0 for a,b in zip(frames,frames[1:]))/(len(frames)-1)];mime="audio/wav"
    elif modality=="image":
        pix=_frame(rng,severity,family_variant=family_variant);raw=_png(pix);f=_features_image(pix);mime="image/png"
        localization=synthetic_defect_box(pix)
    elif modality=="video_frames":
        frames=[_frame(rng,severity,n,family_variant) for n in range(6)]
        # A generated six-frame animation, not hospital camera footage.
        obj={"fps":3,"frames":[base64.b64encode(_png(p)).decode("ascii") for p in frames]}
        raw=json.dumps(obj,separators=(",",":")).encode()
        f=[sum(_features_image(p)[0] for p in frames)/len(frames),sum(sum(abs(a-b) for a,b in zip(x,y))/len(x)/255 for x,y in zip(frames,frames[1:]))/5];mime="application/json"
    else:
        n=max(0,min(8,round(severity*7+rng.gauss(0,.8))))
        lines=[]
        for k in range(8):
            code="retry" if k<n else "sample"
            if modality=="logs":
                lines.append(f"T+{k:02d} {code} signal={max(0,1-severity+rng.gauss(0,.09)):.3f}")
            else:
                lines.append("Une interruption du signal est observée." if code=="retry" else "Une observation continue est enregistrée.")
        rng.shuffle(lines)
        raw="\n".join(lines).encode("utf-8")
        if modality=="logs":f=[raw.count(b"retry")/8,sum(float(x.split(b"=")[1]) for x in raw.splitlines())/8]
        else:f=[raw.count("interruption".encode())/8,raw.count("continue".encode())/8]
        mime="text/plain"
    return {"id":f"{modality}-{split}-{label}-{index}" if scenario is None else scenario["id"]+"-"+modality,"modality":modality,"label":label,"split":split,
            "source":"original_synthetic_v2","seed":seed,"mime":mime,"raw":raw,"sha256":sha(raw),"features":f,"localization":localization}

def _fit(rows):
    centers={};variances={}
    for label in LABELS:
        values=[r["features"] for r in rows if r["label"]==label]
        mean=[sum(x[k] for x in values)/len(values) for k in range(len(values[0]))]
        centers[label]=mean
        variances[label]=[max(1e-8,sum((x[k]-mean[k])**2 for x in values)/len(values)) for k in range(len(mean))]
    scales=[max(1e-8,max(r["features"][k] for r in rows)-min(r["features"][k] for r in rows)) for k in range(len(rows[0]["features"]))]
    return centers,variances,scales

def _predict(features,model,method):
    if features is None or any(not math.isfinite(x) for x in features):return "gray"
    centers,variances,scales=model
    if len(features)!=len(scales):return "gray"
    if method=="centroid":
        return min(LABELS,key=lambda label:sum(((x-m)/s)**2 for x,m,s in zip(features,centers[label],scales)))
    return min(LABELS,key=lambda label:sum(math.log(v)+(x-m)**2/v for x,m,v in zip(features,centers[label],variances[label])))

@lru_cache(maxsize=len(MODALITIES))
def fitted_training(modality):
    rows=[sample(modality,label,"train",i) for label in LABELS for i in range(TRAIN_N)]
    return _fit(rows),len(rows),sha("".join(r["sha256"] for r in rows).encode())

@lru_cache(maxsize=1)
def evaluate():
    result=[]
    for modality in MODALITIES:
        model,train_count,train_sha=fitted_training(modality)
        test=[sample(modality,label,"test",i) for label in LABELS for i in range(TEST_N)]
        methods=[]
        for method in ("centroid","gaussian_nb"):
            confusion=[[0]*3 for _ in LABELS]
            for row in test:
                guess=_predict(row["features"],model,method)
                confusion[LABELS.index(row["label"])][LABELS.index(guess)]+=1
            methods.append({"method":method,"accuracy":sum(confusion[i][i] for i in range(3))/len(test),"confusion":confusion})
        result.append({"modality":modality,"train":train_count,"test":len(test),"models":methods,
                       "train_sha256":train_sha,"test_sha256":sha("".join(r["sha256"] for r in test).encode())})
    return {"scope":"synthetic_multimodal_training_lab","labels":list(LABELS),"modalities":result,"train_total":sum(r["train"] for r in result),"test_total":sum(r["test"] for r in result),"clinical_validation":False,"llm_weights_changed":False}

def example(modality,label,index):
    row=sample(modality,label,"test",index)
    model,_,_=fitted_training(modality)
    raw=row.pop("raw")
    return dict(row,base64=base64.b64encode(raw).decode("ascii"),
                predictions={m:_predict(row["features"],model,m) for m in ("centroid","gaussian_nb")})
