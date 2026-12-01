import importlib.util
from pathlib import Path
import pytest

spec=importlib.util.spec_from_file_location('paired',Path(__file__).parents[1]/'benchmarks/evaluate_paired.py')
paired=importlib.util.module_from_spec(spec);spec.loader.exec_module(paired)


def record(arm):
    return dict(pair_id='p1',arm=arm,model_snapshot='fixed-model',objective_hash='a',dataset_hash='b',tools_hash='c',
                input_tokens=100,output_tokens=50,tool_calls=1,elapsed_seconds=2.,numerical_max_abs_error=0.,
                unsupported_claims=0,usage_source='provider',grader_id='blind-reviewer',passed=True,output_sha256='d')


def test_missing_ai_measurement_is_not_zero():
    assert paired.evaluate([])['token_savings'] is None


@pytest.mark.parametrize('change',[{'model_snapshot':'different'},{'usage_source':'estimated'},{'input_tokens':-1}])
def test_invalid_comparison_rejected(change):
    with pytest.raises(ValueError):paired.evaluate([record('with_skill'),{**record('without_skill'),**change}])


def test_paired_real_record_summary():
    a=record('with_skill');b=record('without_skill');b['input_tokens']=120
    result=paired.evaluate([a,b])
    assert result['median_with_minus_without']['input_tokens']==-20
    assert result['pairs']==1
