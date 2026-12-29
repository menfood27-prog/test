"""Run with Python 3 and a Luau CLI on the patched file. No Roblox session required.
Only extracts selected local UI/config functions. Use a reviewed source checkout.
"""
import argparse
import hashlib
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

parser = argparse.ArgumentParser()
parser.add_argument("source", type=Path)
parser.add_argument("--luau", nargs="+", default=["luau"])
args = parser.parse_args()
raw = args.source.read_bytes()
source = raw.decode("utf-8")
print("Source SHA-256:", hashlib.sha256(raw).hexdigest(), flush=True)

def block(first, after, offset=0):
    a=source.index(first,offset)
    return source[a:source.index(after,a+len(first))]

common = r'''
local n = 0
local function check(value, hint)
    if not value then error("assertion "..(n+1)..": "..(hint or ""),2) end
    n+=1
end
local function done(label) print(label, n, "assertions passed") end
local function noop() end
local warn = noop
local task = {wait=noop, defer=function(fn) fn() end, delay=function(_,fn) fn() end}
local fs, dirs = {},{}
local function read(path) return assert(fs[path],"missing") end
local function write(path,data) fs[path]=data end
local function remove(path) fs[path]=nil end
local function exists(path) return fs[path]~=nil end
local function fail() error("simulated failure") end
local isfile,writefile,readfile,delfile,delete_file = exists,write,read,remove,nil
local isfolder,makefolder = function(path) return dirs[path]==true end,function(path) dirs[path]=true end
local function clone(x)
    if type(x)~="table" then return x end
    local copy={}
    for k,v in pairs(x) do copy[k]=clone(v) end
    return copy
end
-- Fake HttpService stores detached tables behind opaque strings. It is not a JSON parser.
local blobs={}
local hs={}
function hs:JSONEncode(v)
    table.insert(blobs,clone(v))
    return "mock-"..#blobs
end
function hs:JSONDecode(s) return clone(assert(blobs[tonumber(s:match("^mock%-(%d+)$"))])) end
local function svc(name) assert(name=="HttpService") return hs end
local visualsui={dir="configs", order={}, pool={}, theme={}, alive=true, retheme=noop, scale=0.85}
local lib=visualsui
local NeverLose={Lib=lib,SearchIndex={},Mobile=true}
local Config={AimHold={}}
local Unloaded=false
local SECRET={private_setting=true}
lib.secrets=SECRET
local path="settings/autoload.txt"
local listfiles=function() return {} end
local function fromhex() return nil end
''' + block('local abc = "ABCDEFGHIJKLMNOPQRSTUVWXYZ','function visualsui:clipboardExport()') + block('function visualsui:apply(data)','local eyes = {}') + block('local store = lib.store;', 'Window:AddConfigCard();',source.index('guard("config"')) + block('function Config.RegisterConfigData','function Config.ValidNameSet') + '''
lib.autoloadfile=path
local function notify(...) end
'''
cfg = common + '''
local mark,field,th,message="A",{Text="A"},{text=true},""
local function say(txt) message=txt end
local function pin(name) mark=name field.Text=name end
local fill,sweep=noop,noop
''' + block('local function keep()\n','local function fill(ls)',source.index('function api:configs(cfg)')) + block('local function automate()', 'local ord = 0',source.index('function api:configs(cfg)')) + '''
check(lib:autoload()==nil)
automate()
check(message=="Autoload on" and fs[path]=="A")
delfile=noop
automate()
check(message=="Delete not verified" and fs[path]=="A")
delfile=fail
automate()
check(message=="Delete failed")
delfile=nil
automate()
check(message=="Delete unavailable")
delete_file=remove
automate()
check(message=="Autoload off" and not fs[path])
delete_file=nil
check(lib:setautoload(nil))
writefile=noop
automate()
check(message=="Write not verified")
writefile=fail
automate()
check(message=="Write failed")
writefile=function() return false end
check(not lib:setautoload("A"))
writefile=write
readfile=nil
automate()
check(message=="File access unavailable" and not fs[path])
readfile=fail
automate()
check(message=="Write not verified" and fs[path]=="A")
automate()
check(message=="Cannot read autoload" and fs[path]=="A")
readfile=read
isfile=fail
automate()
check(message=="Cannot check file")
isfile=function() return 1 end
check(not lib:setautoload(nil))
isfile=exists
delfile=function(p) remove(p) isfile=fail end
check(not lib:setautoload(nil))
delfile=remove isfile=exists
fs[path]="../A"
automate()
check(message=="Invalid autoload name" and fs[path]=="../A")
fs[path]=nil
dirs.settings=nil makefolder=noop
check(not lib:setautoload("A"))
makefolder=function(p) dirs[p]=true end
check(not lib:setautoload("../X"))
check(lib:setautoload(" A.yan ") and fs[path]=="A")
local v,private=0,"do not persist"
lib:hook("x","number",function() return v end,function(value) v=value end)
lib:hook("private_setting","string",function() return private end,noop)
check(lib:store("A")=="A")
check(lib:thaw(fs[slot("A")]).flags.private_setting==nil and lib.pool.private_setting.get()==private)
local original=fs[slot("A")]
field.Text="../bad" v=1
keep()
check(message=="Invalid config name" and fs[slot("A")]==original)
readfile=nil
overwrite()
check(message=="File access unavailable" and fs[slot("A")]==original)
readfile=read
writefile=noop
overwrite()
check(message=="Write not verified")
writefile=write
delfile=noop
toss()
check(message=="Delete not verified" and fs[path]=="A" and mark=="A")
delfile=function(p) if p~=path then remove(p) end end
toss()
check(message=="Deleted. Check autoload" and not fs[slot("A")] and fs[path]=="A")
delfile=remove
pin("A") keep()
field.Text="B"
writefile=function(p,s) if p~=path then write(p,s) end end
brand()
check(message=="Renamed. Check autoload" and fs[slot("B")] and not fs[slot("A")] and fs[path]=="A")
writefile=write
automate()
check(fs[path]=="B")
field.Text="C"
brand()
check(message=="Config renamed" and fs[path]=="C" and fs[slot("C")])
fs[slot("B")]="preserve" field.Text="B"
brand()
check(message=="Name already used" and fs[slot("B")]=="preserve")
isfile=fail
check(not lib:retitle("C","D") and not fs[slot("D")])
isfile=exists delfile=noop field.Text="D"
brand()
check(message=="Copy saved, check original" and fs[slot("D")]==fs[slot("C")])
delfile=remove
toss()
check(message=="Config deleted" and not fs[path])
check(not lib:undoConfigLoad())
v=11 lib:store("X") v=12
check(lib:fetch("X") and v==11 and #configUndo==0)
fs[slot("bad")]="malformed"
check(not lib:fetch("bad",true) and #configUndo==0)
for i=1,4 do
    v=i
    draw("X")
    check(v==11 and #configUndo==math.min(i,3))
end
for i=4,2,-1 do check(lib:undoConfigLoad() and v==i) end
check(not lib:undoConfigLoad())
local bad=false
lib:hook("later","number",function() return v end,function() if bad then error("setter") end end)
v=30 lib:store("X") v=3 bad=true
check(not lib:fetch("X",true) and #configUndo==1 and v==30)
check(not lib:undoConfigLoad() and #configUndo==1)
bad=false check(lib:undoConfigLoad() and v==3)
lib.configApplying=true
check(not lib:fetch("X",true) and not lib:undoConfigLoad())
lib.configApplying=false
lib:hook("broken","json",fail,noop)
check(not lib:store("safe") and fs[slot("safe")]==nil)
check(not lib:fetch("X",true) and v==3 and #configUndo==0)
lib:hook("broken","json",function() return "bad" end,noop,{validate=function() return false end})
check(not lib:store("safe") and fs[slot("safe")]==nil)
done("config")
'''

layout=common+'''
local Vector2={new=function(x,y) return {X=x,Y=y} end}
local UDim2={new=function(...) return {...} end,fromOffset=Vector2.new}
local game={GetService=function() return {GetGuiInset=function() return {Y=24} end} end}
local workspace={CurrentCamera={}}
local pg={X=300}
local function asz(x) return x end
local lip=34
local cols={{frame={},slots={}},{frame={},slots={{frame={}}}}}
''' + block("local stacked = false\n\t\tlocal function viewFor", 'conn(pg:GetPropertyChangedSignal("AbsoluteSize"), fitColumns)') + block('local function windowSize(fallback, factor)', 'function NeverLose:CreateWindow') + '''
local right=cols[2].frame
for _,width in ipairs({300,447,448,750,340,500}) do
    pg.X=width fitColumns()
    local expected=width<448 and cols[1].frame or right
    check(cols[2].slots[1].frame.Parent==expected)
    check(viewFor(right)==expected and right.Visible==(width>=448))
end
cols[3]={frame={}}
pg.X=200 fitColumns()
check(viewFor(right)==right)
for _,size in ipairs({{390,844},{844,390},{360,640},{1024,768},{1280,720}}) do
    local x,y=unpack(size)
    workspace.CurrentCamera.ViewportSize=Vector2.new(x,y)
    local w,h=0,0
    for _,k in ipairs({0.75,1,1.25,1.5}) do
        local dim=windowSize(nil,k)
        check(dim.X*lib.scale<=x-16 and dim.Y*lib.scale<=y-54)
        check(dim.X>=w and dim.Y>=h)
        w,h=dim.X,dim.Y
    end
end
NeverLose.Mobile=false
check(windowSize("PC",1.5)=="PC")
done("layout")
'''

def run(label, code):
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/f"{label}.luau"
        path.write_text(code, encoding="utf-8")
        subprocess.run([*args.luau,str(path)],check=True)
run('config',cfg)
run('layout',layout)
gui=r'''
local function signal()
    return {Connect=function(self,f) self.cb=f end,Fire=function(self,...) if self.cb then self.cb(...) end end}
end
local all={}
local Instance={}
function Instance.new(class)
    local obj={class=class,Activated=signal(),signals={},AbsoluteSize={X=245,Y=200},Visible=true}
    function obj:GetChildren()
        local result={}
        for _,c in ipairs(all) do if c.Parent==self then table.insert(result,c) end end
        return result
    end
    function obj:GetPropertyChangedSignal(k)
        if not self.signals[k] then self.signals[k]=signal() end
        return self.signals[k]
    end
    function obj:Destroy()
        for _,c in ipairs(self:GetChildren()) do c:Destroy() end
        self.Parent=nil
    end
    function obj:IsFocused() return self.focus end
    function obj:ReleaseFocus() self.focus=false end
    table.insert(all,obj)
    return obj
end
local function child(parent,class,index)
    local count=0
    for _,obj in ipairs(parent:GetChildren()) do
        if obj.class==class and obj.Visible then
            count+=1
            if count==(index or 1) then return obj end
        end
    end
    error("missing child: "..class,2)
end
local function dim(...) return {...} end
local UDim2={new=dim,fromOffset=dim,fromScale=dim}
local Vector2,UDim={new=dim},{new=dim}
local Enum=setmetatable({},{__index=function(_,k) return setmetatable({},{__index=function(_,name) return name end}) end})
local function group() return {tab={Container=Instance.new("Frame"),Resize=noop},AddHint=noop} end
'''
home=common+gui+'''
local gFavorites,gSearch,Cleanup=group(),group(),{}
local translations={}
''' + block('local data = [==[\nVISUALS','local function valid(value) return value == "RU"') + '''
lib.Language="RU"
local searchCatalog={{id="HM_ArrayList",name="Enabled Functions List",tag="Extras"}}
local opened,problem
function Config.ControlError(title,msg,detail) problem=msg end
local item={name="Display list",flag="HM_ArrayList",kind="toggle",path="Home / Quick Controls",term="Display list",open=function(x) opened=x end}
NeverLose.SearchIndex.list=item
''' + block('function Config.OpenFeatureSettings(flag, showAll)',';(function()') + block('local touchSize = IS_MOBILE','local quickBtns = {}') + block('local searchRows = {}','local arrGui = Instance.new')+'''
local wrap=child(gSearch.tab.Container,"Frame")
local sf=child(wrap,"ScrollingFrame")
local favorites=child(gFavorites.tab.Container,"ScrollingFrame")
local star=child(searchRows[1].row,"TextButton",2)
if IS_MOBILE then
    check(star.Size[2]*lib.scale>=44 and searchRows[1].row.Size[4]*lib.scale>=44)
    check(searchBox.Size[4]*lib.scale>=44 and child(wrap,"TextButton").Size[1]*lib.scale>=44)
else
    check(star.Size[2]==40 and searchRows[1].row.Size[4]==28 and searchBox.Size[4]==28)
end
check(star.Text=="☆")
star.Activated:Fire()
check(star.Text=="★" and favoriteFlags[1]=="HM_ArrayList")
local fr=child(favorites,"Frame")
check(child(fr,"TextButton").Text=="Список активных функций")
child(fr,"TextButton").Activated:Fire()
check(opened=="Quick Controls")
check(lib:store("home"))
child(fr,"TextButton",2).Activated:Fire()
check(#favoriteFlags==0 and star.Text=="☆")
check(lib:fetch("home",true) and favoriteContains("HM_ArrayList") and star.Text=="★")
check(lib:undoConfigLoad() and #favoriteFlags==0)
check(not validFavoriteData({version=1,flags={"a","a"}}))
check(not validFavoriteData({version=1,flags={[2]="a"}}))
check(not validFavoriteData({version=1,flags={string.rep("x",129)}}))
check(not validFavoriteData({version=2,flags={}}))
check(searchRank(item,"hm_arraylist")==0)
check(searchRank(item,"display")==1)
check(searchRank(item,"list")==2)
check(searchMatch(item,"дополнительно список") and not searchMatch(item,"%%%"))
local function query(q)
    searchBox.Text=q
    searchBox:GetPropertyChangedSignal("Text"):Fire()
end
query("   СПИСОК   АКТИВНЫХ  ")
local row=child(sf,"Frame")
check(not searchRows[1].row.Visible and row~=searchRows[1].row)
searchBox.focus=true
child(row,"TextButton").Activated:Fire()
check(opened==item.term and not searchBox:IsFocused())
child(row,"TextButton",2).Activated:Fire()
check(star.Text=="★" and #favoriteFlags==1)
item.open=fail
child(row,"TextButton").Activated:Fire()
check(problem=="Could not open settings")
problem=nil item.open=function() return false end
child(child(favorites,"Frame"),"TextButton").Activated:Fire()
check(problem=="Could not open settings")
lib.Language="EN"
lib.refreshHomeLanguage()
check(child(child(favorites,"Frame"),"TextButton").Text=="Enabled Functions List")
check(child(sf,"TextLabel").Text:find("No matches",1,true))
query("display")
check(#favoriteStars==2)
query("")
check(#favoriteStars==1 and searchRows[1].row.Visible)
for i=1,20 do toggleFavorite("test_"..i) end
check(#favoriteFlags==20 and not favoriteContains("test_20"))
local entry=lib.pool.integrated_favorite_features
check(not entry.schema.validate(hs:JSONEncode({version=1,flags={"duplicate","duplicate"}})))
check(not pcall(entry.set,"broken") and #favoriteFlags==20)
for i=1,61 do
    NeverLose.SearchIndex[i]={name="Display "..i,flag="D"..i,kind="slider",path="Home",term="Display",open=noop}
end
query("display")
check(child(sf,"TextLabel").Text:find("60",1,true))
local count=0
for _,c in ipairs(sf:GetChildren()) do if c.Visible and c.class=="Frame" then count+=1 end end
check(count==60)
for _,f in ipairs(Cleanup) do f() end
check(lib.refreshHomeLanguage==nil)
done(IS_MOBILE and "home touch" or "home desktop")
'''
run("home_touch","local IS_MOBILE=true\n"+home)
run("home_desktop","local IS_MOBILE=false\n"+home)
controls=common+gui+'''
local Cleanup,IS_MOBILE={},true
local Options,Toggles,buttons,callbacks,actions={},{},{},{},{{id="One",title="First"},{id="Two",title="Second"}}
local Camera={ViewportSize={X=800,Y=400}}
local layer={AbsoluteSize=Camera.ViewportSize}
local UIS={TouchEnabled=true, WindowFocusReleased=signal(), InputChanged=signal(), InputEnded=signal()}
local function track() end
local function inputName() end
local Library={Toggled=false}
local Color3={fromRGB=dim}
local function state(value,callback)
    return {Value=value,SetValue=function(self,x,quiet)
        self.Value=x
        if not quiet and callback then callback(x) end
        return true
    end}
end
Options.CTRL_ProfileName=state("default")
Toggles.KB_On=state(true)
local touchGroup={AddHint=noop}
function touchGroup:AddDropdown(id,cfg) Options[id]=state(cfg.Values[cfg.Default],cfg.Callback) end
function touchGroup:AddButton(cfg) callbacks[cfg.Text]=cfg.Func end
function touchGroup:AddToggle(id,cfg) Toggles[id]=state(cfg.Default,cfg.Callback) end
function touchGroup:AddSlider(id,cfg) Options[id]=state(cfg.Default,cfg.Callback) end
''' + block('local function T(n) local t =','function Config.Toggle(id)')+block('local names, byTitle, byId = {}, {}, {}','local bindGroup = Tabs.Keybind')+block('local refreshBind = function() end','bindGroup:AddDropdown("KB_Feature"')+block('local mobileSizes, syncingMobileSize','local screen = Instance.new("ScreenGui")',source.index('local mobileSizes, syncingMobileSize'))+'''
local positions={}
''' +block('local function buttonDimensions(size)','if type(readfile) == "function" then',source.index('local function buttonDimensions(size)'))+block('local function getMobileSnapshot()', '    do\n        local card = Window:AddConfigCard()')+block('local function profilePath(kind, name)','local function reportProfile(label, operation, kind)')+block('    syncMobileSize = function()\n','    for _, spec in ipairs(actions) do\n        local button = Instance.new("TextButton")',source.index('local function undoProfile(kind)'))+'''
for _,spec in ipairs(actions) do buttons[spec.id]={button={},label={},dot={},stroke={}} end
''' +block('    track(UIS.InputChanged:Connect(function(input)\n        if not drag','    touchGroup:AddButton({ Text = "Arrange visible buttons"')+'''
local function render()
''' +block('        doneMoving.Visible = T("MB_Edit")','            item.button.BackgroundColor3 = flashing')+'''
            layoutButton(spec)
        end
end
check(not profilePath("buttons","../bad") and not profilePath("bad","OK"))
check(not profilePath("keybinds","a.") and not profilePath("buttons",string.rep("x",65)))
check(profilePath("buttons"," same ")~=profilePath("keybinds","same"))
check(not undoProfile("buttons") and not undoProfile("keybinds"))
callbacks["Add button"]()
check(T("MB_One") and T("MB_Show") and not T("MB_Two"))
Options.MB_Size:SetValue(66)
Options.MB_Feature:SetValue("Second")
check(mobileSizes.One==66 and O("MB_Size")==54)
callbacks["Add button"]()
check(positions.One.x~=positions.Two.x or positions.One.y~=positions.Two.y)
Options.MB_Size:SetValue(76)
callbacks["Apply size to all buttons"]()
check(mobileSizes.One==76 and mobileSizes.Two==76)
callbacks["Remove button"]()
check(T("MB_One") and not T("MB_Two"))
Options.MB_Transparency:SetValue(1)
Toggles.MB_Show:SetValue(false)
Toggles.MB_Edit:SetValue(true)
Library.Toggled=true
render()
check(buttons.One.button.Visible and not buttons.Two.button.Visible)
check(buttons.One.label.TextTransparency<=0.3 and doneMoving.Visible)
local ptr={UserInputType="Touch",Position=setmetatable({X=1,Y=1},{__sub=function(a,b) return {X=a.X-b.X,Y=a.Y-b.Y} end})}
drag={input=ptr,id="One",start={X=0,Y=0},x=.5,y=.5}
UIS.InputChanged:Fire({UserInputType="Touch"})
check(drag~=nil)
ptr.Position.X=1000 ptr.Position.Y=-1000
UIS.InputChanged:Fire(ptr)
local w,h=buttonDimensions(76)
check(positions.One.x==1-w/1600 and positions.One.y==h/800)
UIS.InputEnded:Fire(ptr)
check(drag==nil)
captureId="One" drag={}
UIS.WindowFocusReleased:Fire()
check(captureId==nil and drag==nil)
doneMoving.Activated:Fire()
render()
check(not T("MB_Edit") and not buttons.One.button.Visible and not doneMoving.Visible)
Toggles.MB_Show:SetValue(true)
Library.Toggled=false
render()
check(buttons.One.button.Visible and buttons.One.label.TextTransparency==1)
callbacks["Remove all buttons"]()
check(not T("MB_One") and not T("MB_Two"))
Options.KB_One:SetValue("A")
Options.KB_Two:SetValue("A")
check(O("KB_One")=="None" and O("KB_Two")=="A")
check(not validBindingSnapshot({version=1,bindings={One="A",Two="A"}}))
check(not validMobileSnapshot({version=1,positions={One={x=math.huge,y=0}},sizes={},visible={}}))
check(not validMobileSnapshot({version=1,positions={},sizes={One=0/0},visible={}}))
local detached=getMobileSnapshot()
positions.One.x=0.1 mobileSizes.One=42
check(detached.positions.One.x~=0.1 and detached.sizes.One~=42)
check(saveProfile("buttons"))
check(saveProfile("keybinds"))
local bp,kp=profilePath("buttons","default"),profilePath("keybinds","default")
local bdata,kdata=fs[bp],fs[kp]
check(bdata~=kdata and bdata~=nil and kdata~=nil)
mobileSizes.One=78 Options.KB_Two:SetValue("B")
check(loadProfile("buttons") and mobileSizes.One==42 and O("KB_Two")=="B")
check(loadProfile("keybinds") and mobileSizes.One==42 and O("KB_Two")=="A")
check(undoProfile("buttons") and mobileSizes.One==78 and O("KB_Two")=="A")
check(undoProfile("keybinds") and O("KB_Two")=="B")
check(fs[bp]==bdata and fs[kp]==kdata)
fs[kp]=bdata check(not loadProfile("keybinds"))
fs[kp]=string.rep("x",65537) check(not loadProfile("keybinds"))
fs[kp]="bad" check(not loadProfile("keybinds"))
fs[kp]=kdata
readfile=nil
check(not saveProfile("buttons") and not loadProfile("buttons"))
readfile=read writefile=nil
check(not saveProfile("keybinds"))
writefile=function() return false end
check(not saveProfile("keybinds"))
writefile=noop
check(not saveProfile("keybinds"))
writefile=write
local old=Toggles.MB_Show.SetValue
Toggles.MB_Show.SetValue=function(self) self.SetValue=old return false end
local ok,msg=loadProfile("buttons")
check(not ok and msg=="Load failed; previous settings restored" and mobileSizes.One==78 and #history.buttons==0)
for i=1,4 do mobileSizes.One=50+i check(loadProfile("buttons")) end
readfile=nil
for i=4,2,-1 do check(undoProfile("buttons") and mobileSizes.One==50+i) end
check(not undoProfile("buttons") and not undoProfile("keybinds"))
readfile=read
check(lib:store("mixed"))
mobileSizes.One=42 Options.KB_Two:SetValue("C")
check(lib:fetch("mixed",true) and mobileSizes.One==52 and O("KB_Two")=="B")
check(lib:undoConfigLoad() and mobileSizes.One==42 and O("KB_Two")=="C")
check(select(2,buttonDimensions(40))==44)
IS_MOBILE=false check(select(2,buttonDimensions(40))==32)
check(loadProfile("buttons") and loadProfile("keybinds"))
for _,cleanup in ipairs(Cleanup) do cleanup() end
check(#history.buttons==0 and #history.keybinds==0)
local oldSetter=Toggles.MB_One.SetValue
Toggles.MB_One.SetValue=function(self) self.SetValue=oldSetter return false end
local changed,status=loadProfile("buttons")
check(not changed and status=="Load failed; previous settings restored" and #history.buttons==0)
local prevSetter=Options.KB_Two.SetValue
Options.KB_Two.SetValue=function(self) self.SetValue=prevSetter return false end
changed,status=loadProfile("keybinds")
check(not changed and status=="Load failed; previous settings restored" and #history.keybinds==0)
done("controls")
'''
run("controls",controls)
adapters=common+gui+'''
local function makeRow() return {} end
local function tolerant(value) return value end
local function attach() return {} end
local Group={}
Group.__index=Group
local function wrap(tab) return setmetatable({tab=tab},Group) end
''' + block('local function wrapSection(sec, searchPath, searchOpen)', 'local function pageSignal(node)')+block('local function controlSection(section)','local function createTab(title,icon)') + block('function Group:AddHint(text)', 'function Group:AddButton(config)')+'''
local captions={}
local section=wrapSection({label=function(_,opts) table.insert(captions,opts) return {} end})
local test=wrap(controlSection(section))
test:AddLabel("unused")
check(#captions==0)
test:AddHint("abc")
check(#captions==1 and captions[1].wrap and captions[1].name=="abc")
local function cardSize(touch, scale)
    visualsui.mobile=touch
    local sc=scale
    local function crate(col,h) return {height=h} end
    local th={}
    local function new(class,properties,parent)
        parent[class]=properties
        return properties
    end
    local rnd=noop
''' + block('local mobile = visualsui.mobile\n\t\t\tlocal hit','table.insert(cards,',source.index('function api:configs(cfg)')) + block('local deck = new("Frame", {','local turn, hint = 0, false',source.index('function api:configs(cfg)')) + '''
    check(deck.UIGridLayout.FillDirectionMaxCells==(touch and 3 or 6))
    check(deck.UIGridLayout.CellSize[4]*scale >= (touch and 44 or 28))
    check(deck.Position[2]+deck.Size[4]<note.Position[2])
    check(note.Position[2]+note.Size[4]<=card.height)
end
cardSize(true,.85)
cardSize(false,1)
local quickMap=table.create(13,true)
local grid=Instance.new("Frame")
local gl={}
local gQuick=group()
local IS_MOBILE=true
local touchSize=52
''' + block('local quickColumns\n','for idx, spec in ipairs(quickMap)') + '''
check(gl.CellSize[1]==.5 and grid.Size[4]==396)
grid.AbsoluteSize.X=190
grid.signals.AbsoluteSize:Fire()
check(gl.CellSize[1]==1 and grid.Size[4]==732)
grid.AbsoluteSize.X=200
grid.signals.AbsoluteSize:Fire()
check(gl.CellSize[1]==.5 and grid.Size[4]==396)
done("adapters")
'''
run("adapters",adapters)

toggle=common+gui+'''
local function toggleValue(id,fallback) return fallback end
local spec={id="One",title="List",toggle="HUD"}
local Library,UIS={Toggled=false},{GetFocusedTextBox=noop}
local Toggles={HUD={Value=false,SetValue=function(self,v) self.Value=v return true end},MB_One={Value=true},MB_Show={Value=true},MB_Edit={Value=false}}
local button=Instance.new("TextButton")
''' + block('local function T(n) local t =','local function notify(title, text)') +block('        button.Activated:Connect(function()\n            if Unloaded or spec.hold', '    end\n    track(UIS.InputChanged:Connect')+'''
button.Activated:Fire() check(T("HUD"))
button.Activated:Fire() check(not T("HUD"))
Library.Toggled=true button.Activated:Fire() check(not T("HUD"))
Library.Toggled=false Toggles.MB_Edit.Value=true button.Activated:Fire() check(not T("HUD"))
Toggles.MB_Edit.Value=false Toggles.MB_Show.Value=false button.Activated:Fire() check(not T("HUD"))
Toggles.MB_Show.Value=true UIS.GetFocusedTextBox=function() return {} end
button.Activated:Fire() check(not T("HUD"))
done("toggle")
'''
run("toggle",toggle)
