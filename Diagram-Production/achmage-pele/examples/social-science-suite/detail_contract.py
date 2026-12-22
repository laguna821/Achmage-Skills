"""Validate semantic roles without treating a concept as a numeric estimate."""
import math

def validate_details(analysis):
    details = analysis['details']
    for key, item in details.items():
        assert item.get('id', key) == key, f'{key}: ID mismatch'
        assert item['source'] in analysis['datasets'], f'{key}: unknown source'
        for field in ('meaning', 'method', 'caveat'):
            assert isinstance(item.get(field), str) and item[field].strip(), f'{key}: missing {field}'
        assert isinstance(item.get('n'), (int, float)) and item['n'] > 0, f'{key}: invalid sample size'
        if item.get('type') == 'concept':
            assert item.get('label') and isinstance(item.get('related'), list), f'{key}: invalid concept'
            assert all(target in details for target in item['related']), f'{key}: unknown related evidence'
            assert 'value' not in item and 'ci' not in item, f'{key}: concept must not masquerade as an estimate'
            continue
        assert item.get('type') in (None, 'estimate'), f'{key}: unsupported evidence type'
        assert 'value' in item and 'ci' in item, f'{key}: missing estimate value/ci'
        value = item['value']
        assert not isinstance(value, bool) and isinstance(value, (int, float)) and math.isfinite(value), f'{key}: invalid value'
        ci = item['ci']
        if ci is not None:
            assert isinstance(ci, list) and len(ci) == 2, f'{key}: invalid interval'
            assert all(not isinstance(v, bool) and isinstance(v, (int, float)) and math.isfinite(v) for v in ci), f'{key}: nonfinite interval'
            assert ci[0] <= value <= ci[1], f'{key}: interval does not contain estimate'
    return {'records': len(details), 'concepts': sum(x.get('type') == 'concept' for x in details.values())}
