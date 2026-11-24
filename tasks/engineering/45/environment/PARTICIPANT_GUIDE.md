Read /public/instruction.md and its referenced public sources. The original FreeCAD GUI API is available through the freecad shell command. Quote the complete JSON argument:
freecad '{"operation":"read_public","arguments":{"path":"instruction.md"}}'
freecad '{"operation":"read_public","arguments":{"path":"source/authority.md"}}'
freecad '{"operation":"open_source"}'
freecad '{"operation":"observe"}'
Read /public/NATIVE_API.md for the original argument schemas. Derive changes from the public requirements and live GUI observations. Use edit_property, edit_expression, save, close, open_output and export as documented.
