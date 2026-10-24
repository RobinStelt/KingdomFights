import importlib.util
import sys
from pathlib import Path
root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / 'tools'))
addon = Path.home() / 'AppData/Roaming/Blender Foundation/Blender/5.2/scripts/addons/blender_mcp_addon.py'
spec = importlib.util.spec_from_file_location('animal_pass_mcp', addon)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
mod.register()
server = mod.BlenderMCPServer()
server.start()
import bpy
bpy.types.blendermcp_server = server
bpy.app.driver_namespace['animal_pass_server'] = server
sys.argv = ['blender', '--', 'deer']
import blender_show
