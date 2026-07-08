"""JSON schema for Gemini structured output.

This schema is used with Gemini's structured output mode to ensure the LLM
returns data in the exact format our Pydantic models expect. Using structured
output avoids the need to hand-parse free text and reduces hallucinated formats.
"""

MTO_JSON_SCHEMA = {
    "type": "object",
    "properties": {
        "drawing_meta": {
            "type": "object",
            "properties": {
                "drawing_no": {"type": "string", "description": "Drawing number"},
                "revision": {"type": "string", "description": "Revision number"},
                "line_number": {"type": "string", "description": "Line number identifier"},
                "nps": {"type": "string", "description": "Nominal Pipe Size in inches"},
                "material_class": {"type": "string", "description": "Material class/spec"},
                "service": {"type": "string", "description": "Service type"},
                "design_pressure": {"type": "string", "description": "Design pressure"},
                "design_temperature": {"type": "string", "description": "Design temperature"},
            },
        },
        "items": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "item_no": {"type": "integer", "description": "Sequential item number"},
                    "category": {
                        "type": "string",
                        "enum": ["PIPE", "FITTING", "FLANGE", "VALVE", "GASKET", "BOLT", "SUPPORT"],
                        "description": "Component category",
                    },
                    "description": {
                        "type": "string",
                        "description": "Full engineering description",
                    },
                    "size_nps": {
                        "type": "string",
                        "description": "Nominal Pipe Size in inches",
                    },
                    "schedule_rating": {
                        "type": "string",
                        "description": "Schedule or pressure class",
                    },
                    "material_spec": {
                        "type": "string",
                        "description": "ASTM/ASME material grade",
                    },
                    "end_type": {
                        "type": "string",
                        "enum": ["BW", "SW", "THD", "FLGD"],
                        "description": "End connection type",
                    },
                    "quantity": {
                        "type": "number",
                        "description": "Item quantity",
                    },
                    "unit": {
                        "type": "string",
                        "enum": ["M", "EA", "SET", "NO"],
                        "description": "Unit of measure",
                    },
                    "length_m": {
                        "type": "number",
                        "description": "Total length in metres (pipe only)",
                    },
                    "confidence": {
                        "type": "number",
                        "description": "Extraction confidence 0.0-1.0",
                    },
                    "remarks": {
                        "type": "string",
                        "description": "Additional remarks",
                    },
                },
                "required": ["item_no", "category", "description", "size_nps", "quantity", "unit"],
            },
        },
        "summary": {
            "type": "object",
            "properties": {
                "total_pipe_length_m": {"type": "number"},
                "fittings": {"type": "integer"},
                "flanges": {"type": "integer"},
                "valves": {"type": "integer"},
                "gaskets": {"type": "integer"},
                "bolt_sets": {"type": "integer"},
                "field_welds": {"type": "integer"},
            },
        },
    },
    "required": ["drawing_meta", "items", "summary"],
}
