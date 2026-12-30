import time, lightLab as L
L.put("UnityEngine.QualitySettings.vSyncCount","0"); L.put("UnityEngine.Application.targetFrameRate","1000")
L.light("hold", height=0); L.do("load", file="persistent", save="LightLab"); time.sleep(4); L.do("editor", craft="Heavy Shuttle", facility="VAB"); L.call("GpuProbe.launch"); time.sleep(10)
L.call("GpuProbe.ui", on=0); print(L.light("state")); print(L.light("sun", elevation=45, morning=1)); time.sleep(5); print(L.light("state"))
L.light("cam", pitch=8, heading=140, distance=70); time.sleep(5); L.shot(L.LAB+"/first/pad.png"); L.cost("pad first look")
