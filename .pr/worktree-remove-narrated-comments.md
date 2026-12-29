code 의 동작을 말로 풀어쓴 comment 와 docstring 을 지운다

동작은 code 에 있으니 말로 다시 적은 글을 두지 않기로 사용자가 정했다. 이 pr 은 이미 있던 그런 글을 지운다.

# 지운 것

- `funnel/template/funnel.html`, `funnel/template/funnel-line-chart.html`: 바로 아랫줄이나 같은 줄이 하는 일을 적은 JavaScript 와 CSS 의 comment
- `funnel/template/line_chart_step_wise_conversion.sql`: CTE 마다 무엇을 하는지 적은 comment. BigQuery 로 보내는 sql 에서도 이 comment 가 빠지고, query 는 같다.
- `test_app.py`: `FakeBigQuery` 가 무엇을 답하는지 적은 docstring

# 남긴 것

- `funnel/model/column_chart_request.py` 의 `use_enum_values` 의 comment: 왜 켰는지를 적었다.
- `funnel-line-chart.html` 의 Highcharts 문서의 link: 바깥 library 의 문서다.
- `funnel.html` 의 comment 로 막아 둔 code: 동작을 설명한 글이 아니다.
- `README.md`: install 하고 띄우는 법이다.

# 확인

`pytest` 가 통과한다.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
