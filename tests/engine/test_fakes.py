from tests.conftest import text_response, tool_response


def test_fake_responses_carry_usage():
    text = text_response("hi")
    assert text.usage.input_tokens == 100
    assert text.usage.output_tokens == 20
    tool = tool_response("run_sql", {}, input_tokens=7, output_tokens=3)
    assert tool.usage.input_tokens == 7
    assert tool.usage.output_tokens == 3
