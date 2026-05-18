from app.services.ai_parser import match_field_name, FIELD_MAPPINGS

# Check what '案由' maps to
print(f"match_field_name('案由') = {match_field_name('案由')}")

# Check case_name mappings
print(f"case_name mappings: {FIELD_MAPPINGS.get('case_name')}")
