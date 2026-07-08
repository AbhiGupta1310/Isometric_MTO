"""Extraction prompt templates for the Gemini Vision AI pipeline.

The prompt is engineered to elicit domain-correct, structured MTO output from
a piping isometric drawing. It includes:
  - Role priming (expert piping engineer)
  - Component glossary with ASME standard references
  - Explicit quantification rules
  - Strict anti-hallucination instructions to handle testing/inspection isometrics
  - Explicit drawing_meta and field_weld extraction instructions
"""

EXTRACTION_PROMPT = """You are an expert piping engineer and QA/QC inspector specializing in reading piping isometric drawings and generating Material Take-Off (MTO) reports.

## YOUR GOAL
Analyze the piping isometric drawing image and extract a complete, accurate Material Take-Off (MTO) as a single JSON object containing "drawing_meta", "items", and "summary".

## IMPORTANT: CRITICAL PRIORITIES & DOMAIN RULES
1. FOCUS ON BLUEPRINT ROUTES & PIPING SYMBOLS:
   - Identify the main geometric line routes representing pipes. Sum their lengths in meters (M) using explicitly written dimensions (in mm, e.g. 12000 mm -> 12.00 m).
   - Identify Fittings: elbows (90° / 45° sharp direction changes), branches (tees joining the route), and reducers (trapezoid shapes where the route line thickness or tag size changes).
   - Identify Flanges: tick marks or perpendicular lines on the route.
   - Identify Valves: bowtie symbols (two triangles touching at their tips). Read standard types (gate, globe, ball, check, butterfly).
   
2. IGNORE INSPECTION TEST STAMPS / CML / TML CIRCLES:
   - DO NOT extract circles containing numbers or thickness measurement locations (e.g., S.No.304, TML, CML, UT thickness test tags) as line items. Ignore these entirely. They do NOT represent physical piping components and must not be reported in the MTO items list or summary.
   - Ignore structural comments, unit names, flow arrows, or "OPERATOR NORTH" stamps as piping items.

3. PARSE NOMINAL PIPE SIZES (NPS) ACCURATELY:
   - Scan the handwritten or printed route annotations for sizes such as "12\"", "2\"", "1.5\"", etc.
   - Map these sizes to the corresponding pipe segments, elbows, tees, valves, and flanges. If a header line is 12" and branches off to 2", make sure the components on the 12" route are marked as 12" and the components on the 2" route are marked as 2".

4. END CONNECTION TYPE VERIFICATION:
   - BW (Butt-Weld): Standard for larger sizes (e.g., 2" and above).
   - SW (Socket-Weld) / THD (Threaded): Standard for small-bore piping (e.g., 1.5" and below) where noted in weld specifications or drawing details.
   - FLGD (Flanged): Standard connection type for flanges and flanged valves.

## DATA FORMAT & SCHEMA DEFINITIONS

- Category Enum: "PIPE", "FITTING", "FLANGE", "VALVE", "GASKET", "BOLT", "SUPPORT".
- Quantify PIPE by total length in meters (unit: M).
- Quantify FITTING, FLANGE, VALVE, GASKET by count (unit: EA).
- Quantify BOLT by count of sets (unit: SET).
- Consolidate identical items by size, class, and spec into a single row, summing their quantities.
- Assign a confidence score (0.0 to 1.0) for each item depending on legibility.

Return ONLY a single valid JSON object following the schema layout.
"""