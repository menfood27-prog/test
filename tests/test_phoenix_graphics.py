"""Run isolated rendering checks against reviewed source with the graphics patch.
Usage: python3 tests/test_phoenix_graphics.py path/to/austerity.lua [--luau luau]
No network, game startup, real file API, or live render loop is used by these models.
"""
import argparse
import hashlib
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

parser = argparse.ArgumentParser()
parser.add_argument("source", type=Path)
parser.add_argument("--luau", nargs="+", default=["luau"])
args = parser.parse_args()
raw = args.source.read_bytes()
src = raw.decode("utf-8")
print("Source SHA-256:", hashlib.sha256(raw).hexdigest(), flush=True)


def part(start, end, after=""):
    left = src.index(start, src.index(after))
    return src[left:src.index(end, left + len(start))]


def run(name, code):
    with TemporaryDirectory() as folder:
        path = Path(folder) / (name + ".luau")
        path.write_text(code + '\nprint("' + name + '", count, "assertions passed")\n', encoding="utf-8")
        subprocess.run([*args.luau, str(path)], check=True)


actions = part("    local actions = {\n", "    local names, byTitle, byId", 'local function createTab(title,icon)')
ids = re.findall(r'\bid = "([^"]+)"', actions)
if ids[-1] != "FPSBooster" or len(ids) != len(set(ids)):
    raise ValueError("Unexpected graphics shortcut or duplicate control ID")
for start, end in [("local searchCatalog = {", "local searchRows = {}"),
                   ("local ARRAY_ITEMS = {", "local arrPills = {}")]:
    if part(start, end).count('id = "EX_FPSBooster"') != 1:
        raise ValueError("Missing or repeated FPS Booster in " + start)
if src.count('gSrv:AddToggle("EX_FPSBooster"') != 1 or 'gSrv:AddButton({ Text = "FPS Booster (Potato Mode)"' in src:
    raise ValueError("Expected one reversible toggle")
print("Control IDs:", len(ids), flush=True)

common = r'''
local count, warnings = 0, {}
local function check(value, context)
    count += 1
    if not value then error("check "..count..": "..(context or ""), 2) end
end
local function warn(msg) table.insert(warnings, msg) end
local function fail() error("simulated failure") end
local ALIVE, Unloaded = true, false
local ESP = {}
local Color3 = {fromRGB = function(r,g,b) return {r,g,b} end}
local function node(kind, data, children)
    local obj = data or {}
    obj.ClassName = kind
    obj.children = children or {}
    function obj:IsA(class)
        return class == self.ClassName or (class == "BasePart" and
            (self.ClassName == "Part" or self.ClassName == "MeshPart" or self.ClassName == "Terrain"))
    end
    function obj:IsDescendantOf(_) return not self.detached end
    function obj:FindFirstAncestorOfClass(class) return class == "Model" and self.model end
    function obj:GetChildren() return self.children end
    function obj:FindFirstChildOfClass(class)
        for _,v in ipairs(self.children) do if v:IsA(class) then return v end end
    end
    return obj
end
local Lighting = node("Lighting",{GlobalShadows=true,Brightness=1.5})
'''

driver = common + r'''
local Workspace = node("Workspace")
local Enum = {Material={SmoothPlastic="smooth"}}
local function svc(name) assert(name=="Lighting") return Lighting end
local Cleanup, messages, buttons = {}, {}, {}
local control
local gSrv = {}
function gSrv:AddToggle(name, config)
    assert(name=="EX_FPSBooster" and config.Default==false)
    control=config.Callback
end
function gSrv:AddButton(config) buttons[config.Text]=config.Func end
local function notify(_,s) table.insert(messages,s) end
local function last() return messages[#messages] or "" end
local render = {live=nil}
function render:Connect(callback)
    assert(not self.live, "leaked sample")
    self.live=callback
    return {Disconnect=function() self.live=nil end}
end
function render:fire(dt) if self.live then self.live(dt) end end
local RunService={RenderStepped=render}
local threads={}
local task={wait=coroutine.yield}
function task.defer(fn) table.insert(threads, coroutine.create(fn)) end
local function step()
    local co=table.remove(threads,1)
    if not co then return end
    local ok,err=coroutine.resume(co)
    assert(ok,err)
    if coroutine.status(co)~="dead" then table.insert(threads,co) end
end
local function flush()
    local steps=0
    while #threads>0 do step() steps+=1 assert(steps<1000,"unbounded task") end
end
local function unload()
    Unloaded=true
    for _,fn in ipairs(Cleanup) do fn() end
    flush()
end
local lib={Language="EN"}
local NeverLose={Lib=lib}
local translations={}
''' + part('local data = [==[\nVISUALS', 'local function valid(value) return value == "RU"') + part(
    'local FB = { On = false };', 'local applyFullbright,', 'guard("lighting", function()'
) + '\nESP.ApplyLighting = applyAll\n' + part(
    '-- Local graphics settings.', '-- End local graphics settings.'
) + '''
local refresh=buttons["Refresh graphics"]
local report=buttons["Graphics report"]
local measure=buttons["Measure FPS (5 s)"]
local function set(v) control(v) flush() end
local function makePart() return node("Part",{Material="wood",CastShadow=true}) end
local function newWater() return node("Terrain",{WaterWaveSize=0.4,WaterWaveSpeed=8,WaterReflectance=0.25,WaterTransparency=0.6}) end
'''

run("graphics", driver + '''
local water, tile, model, ignored = newWater(), makePart(), makePart(), makePart()
model.model=true
ignored.detached=true
water.WaterWaveSize,water.WaterReflectance=0,0
local effects={}
for _,kind in ipairs({"Trail","ParticleEmitter","Smoke","Fire","Sparkles"}) do
    table.insert(effects,node(kind,{Enabled=true}))
end
local disabled=node("Sparkles",{Enabled=false})
local other=node("PointLight",{Enabled=true})
Workspace.children={water,tile,model,ignored,node("Folder",{},effects),disabled,other}
report() check(last()=="No graphics changes yet")
refresh() check(last()=="FPS Booster is off")
check(#threads==0 and tile.CastShadow)
set(true)
check(not Lighting.GlobalShadows and not tile.CastShadow and tile.Material=="smooth")
check(model.CastShadow and model.Material=="wood" and ignored.CastShadow)
check(water.WaterWaveSpeed==0 and water.WaterTransparency==0 and water.Material==nil)
for _,fx in ipairs(effects) do check(fx.Enabled==false) end
check(other.Enabled and not disabled.Enabled)
report() check(last()=="Scanned 12 / changed 9",last())
effects[1].Enabled=true
disabled.Enabled=true
water.WaterTransparency=.8
tile.Material="metal"
set(false)
check(Lighting.GlobalShadows and tile.CastShadow and tile.Material=="metal")
check(water.WaterWaveSize==0 and water.WaterReflectance==0 and water.WaterTransparency==.8 and water.WaterWaveSpeed==8)
check(disabled.Enabled and effects[1].Enabled and effects[3].Enabled)
report() check(last()=="Restored 6 / left untouched 3",last())
set(true)
local fresh=makePart()
table.insert(Workspace.children,fresh)
tile.Material="glass"
water.WaterWaveSpeed=12
refresh() flush()
check(not fresh.CastShadow and tile.Material=="smooth" and water.WaterWaveSpeed==0)
refresh() flush()
set(false)
check(tile.Material=="glass" and fresh.CastShadow and water.WaterWaveSpeed==12)
set(true)
unload()
check(Lighting.GlobalShadows and tile.Material=="glass" and water.WaterWaveSpeed==12)
check(#warnings==0 and #threads==0)
''')

run("scheduling",driver+'''
local parts=Workspace.children
for i=1,505 do parts[i]=makePart() end
control(true)
control(false)
flush()
check(parts[1].CastShadow and #threads==0)
control(true)
step()
check(not parts[200].CastShadow and parts[201].CastShadow)
report() check(last()=="Graphics update in progress")
measure() check(not render.live and last()=="Wait for graphics changes to finish")
control(false)
flush()
check(parts[1].CastShadow and parts[505].CastShadow and Lighting.GlobalShadows)
control(true) step() refresh() flush()
check(not parts[505].CastShadow)
control(false) step()
local restored=0
for _,piece in ipairs(parts) do if piece.CastShadow then restored+=1 end end
check(restored==200)
control(true) flush()
local disabled=0
for _,piece in ipairs(parts) do if not piece.CastShadow then disabled+=1 end end
check(disabled==505)
control(false) step()
unload()
for _,piece in ipairs(parts) do assert(piece.CastShadow and piece.Material=="wood") end
check(Lighting.GlobalShadows and #threads==0)
control(true) flush()
check(parts[1].Material=="wood")
''')

run("limits",driver+'''
local nodes=Workspace.children
for i=1,20001 do nodes[i]=node("Folder") end
nodes[20000]=makePart()
nodes[20001]=makePart()
set(true)
check(not nodes[20000].CastShadow and nodes[20001].CastShadow)
check(last():find("Scanned 20000",1,true) and last():find("Scan limit reached",1,true),last())
set(false)
check(nodes[20000].CastShadow)
nodes[20001]=nil
set(true)
report() check(not last():find("Scan limit reached",1,true))
unload()
check(nodes[20000].CastShadow)
''')

run("lighting",driver+'''
ESP.ShaderLighting={GlobalShadows=false,Brightness=2}
ESP.AdvancedLighting={GlobalShadows=true,Brightness=3}
applyAll()
check(Lighting.GlobalShadows and Lighting.Brightness==3)
set(true)
check(not Lighting.GlobalShadows and Lighting.Brightness==3)
ESP.ShaderPriority="salad"
applyAll()
check(not Lighting.GlobalShadows and Lighting.Brightness==2)
set(false)
check(not Lighting.GlobalShadows and Lighting.Brightness==2)
ESP.ShaderLighting=nil
applyAll()
check(Lighting.GlobalShadows and Lighting.Brightness==3)
set(true)
ESP.AdvancedLighting=nil
applyAll()
check(not Lighting.GlobalShadows and Lighting.Brightness==1.5)
set(false)
check(Lighting.GlobalShadows)
ESP.ApplyLighting=nil
set(true)
check(not Lighting.GlobalShadows)
set(false)
check(Lighting.GlobalShadows)
Lighting.GlobalShadows=false
set(true)
Lighting.GlobalShadows=true
unload()
check(Lighting.GlobalShadows)
''')

run("errors",driver+'''
local access=true
local enabled=true
local fx=node("Trail")
setmetatable(fx,{
    __index=function(_,k)
        if k=="Enabled" then if not access then fail() end return enabled end
    end,
    __newindex=function(t,k,v)
        if k=="Enabled" then if not access then fail() end enabled=v else rawset(t,k,v) end
    end
})
local tile=makePart()
local blocked=node("Folder")
blocked.GetChildren=fail
Workspace.children={blocked,fx,tile}
set(true)
check(last():find("Errors 1",1,true) and not enabled and not tile.CastShadow)
access=false
set(false)
check(tile.CastShadow and not enabled and last():find("Errors 1",1,true))
access=true
refresh() flush()
check(enabled)
local noWrite=node("Smoke")
setmetatable(noWrite,{__index={Enabled=true},__newindex=function() end})
Workspace.children={noWrite,tile}
set(true)
check(last():find("Errors 1",1,true) and noWrite.Enabled and not tile.CastShadow)
unload()
check(tile.CastShadow)
''')

run("frame_sample",driver+'''
measure() measure()
check(render.live and last()=="FPS sample already running")
render:fire(0) render:fire(math.huge) render:fire(-1) render:fire(0/0)
for i=1,38 do render:fire(0.125) end
check(render.live~=nil)
render:fire(.25)
check(last()=="Average 7.8 FPS / slowest frame 250.0 ms",last())
check(render.live==nil)
measure()
control(true)
check(not render.live and last()=="FPS sample cancelled")
flush()
lib.Language="RU"
measure()
check(last()=="Замер FPS за 5 секунд")
for i=1,40 do render:fire(0.125) end
check(last()=="В среднем 8.0 FPS / самый долгий кадр 125.0 мс",last())
measure() unload()
check(not render.live)
''')

sky = common + '''
local now, selected, stars, created, switches = 0, "Default", 0, 0, 0
local os={clock=function() return now end}
local function O(key)
    if key=="VS_Preset" then return selected end
    if key=="VS_Stars" then return stars end
end
local Options={VS_Preset={SetValue=function(_,v) selected=v end}}
local skies={}
function Lighting:GetChildren()
    local attached={}
    for _,obj in ipairs(skies) do
        if obj.Parent==self and not obj.destroyed then table.insert(attached,obj) end
    end
    return attached
end
local failCreate, failAttach=false,false
local Instance={}
function Instance.new(class)
    assert(class=="Sky")
    if failCreate then fail() end
    created+=1
    local obj=node("Sky")
    function obj:Destroy() self.Parent=nil self.destroyed=true end
    if failAttach then
        setmetatable(obj,{__newindex=function(t,key,v)
            if key=="Parent" and v==Lighting then fail() end
            rawset(t,key,v)
        end})
    end
    table.insert(skies,obj)
    return obj
end
local function gameSky()
    local sky=Instance.new("Sky")
    sky.Name="AusteritySky"
    sky.Parent=Lighting
    return sky
end
local fxSky, origSkies=nil,{}
ESP.Sky={Box="Off"}
ESP.SetSkyBox=function() switches+=1 end
''' + part('    local SKY_PRESETS = {','    local shaderCards') + part(
    '    local lastSkyName = "Default"', '    local function restoreLighting()'
)

run("sky_recovery",sky+'''
local original=gameSky()
updateAdvancedSky()
check(original.Parent==Lighting and not fxSky)
failCreate=true
selected="Starry Night"
check(not pcall(updateAdvancedSky))
check(not fxSky and original.Parent==Lighting and not ESP.AdvancedSkyActive)
failCreate=false
now=1.99 updateAdvancedSky()
check(not fxSky)
now=2 updateAdvancedSky()
local first=fxSky
check(first and first.Parent==Lighting and not original.Parent and first.StarCount==0)
check(switches==1 and ESP.AdvancedSkyActive and lastSkyName==selected)
first.SkyboxBk="changed"
local replacement=gameSky()
stars=1250
updateAdvancedSky()
check(first.SkyboxBk==SKY_PRESETS[selected].bk and first.StarCount==1250)
check(not replacement.Parent and hiddenSkies==2)
replacement.Parent=Lighting
updateAdvancedSky()
check(not replacement.Parent and hiddenSkies==2)
replacement.Parent="elsewhere"
first:Destroy()
updateAdvancedSky()
check(fxSky~=first and fxSky.Parent==Lighting and fxSky.StarCount==1250)
local before=fxSky
for key,face in pairs(faceNames) do check(fxSky[key]==SKY_PRESETS[selected][face]) end
selected="Deep Space"
failAttach=true
check(not pcall(updateAdvancedSky))
check(fxSky==before and fxSky.Parent==Lighting and not before.destroyed)
check(skies[#skies].destroyed and lastSkyName=="Starry Night")
failAttach=false
selected="Blood Moon"
updateAdvancedSky()
check(fxSky~=before and before.destroyed and fxSky.Parent==Lighting)
check(lastSkyName=="Blood Moon" and switches==1)
ESP.DeactivateAdvancedSky()
check(selected=="Default" and original.Parent==Lighting and not ESP.AdvancedSkyActive)
check(replacement.Parent=="elsewhere" and switches==2 and not fxSky and hiddenSkies==0)
selected="Deep Space"
updateAdvancedSky()
fxSky:Destroy()
failCreate=true
check(not pcall(updateAdvancedSky))
check(original.Parent==Lighting and not fxSky and not ESP.AdvancedSkyActive)
selected="Default"
updateAdvancedSky()
failCreate=false
now=100
updateAdvancedSky()
check(not fxSky and original.Parent==Lighting)
''')

run("sky_limit",sky+'''
for i=1,65 do gameSky() end
selected="Starry Night"
updateAdvancedSky()
check(hiddenSkies==64 and #warnings==1)
check(#Lighting:GetChildren()==2)
updateAdvancedSky()
check(#warnings==1 and hiddenSkies==64)
ALIVE=false
releaseAdvancedSky()
check(#Lighting:GetChildren()==65 and not fxSky and hiddenSkies==0)
check(switches==1 and not next(origSkies))
releaseAdvancedSky()
check(#Lighting:GetChildren()==65 and switches==1)
''')

run("graphics_ownership",driver+'''
local obj=node("Trail")
local value,mode=true,"deny"
setmetatable(obj,{
    __index=function(_,k) if k=="Enabled" then return value end end,
    __newindex=function(t,k,v)
        if k~="Enabled" then rawset(t,k,v) return end
        if mode=="deny" then fail() end
        value=v
        if mode=="late" then fail() end
    end
})
Workspace.children={obj}
set(true)
check(value==true and last():find("Errors 1",1,true))
mode="allow" value=false
set(false)
check(value==false, "unowned change was overwritten")
mode="late" value=true
set(true)
check(value==false)
mode="allow"
set(false)
check(value==true, "did not restore a confirmed write")
Workspace.children={}
set(true)
ESP.ApplyLighting=fail
set(false)
check(not Lighting.GlobalShadows and last():find("Errors 1",1,true))
ESP.ApplyLighting=applyAll
refresh() flush()
check(Lighting.GlobalShadows)
measure()
local stale=render.live
set(true)
measure()
stale(6)
check(render.live~=nil and render.live~=stale)
unload()
check(not render.live and Lighting.GlobalShadows)
''')
