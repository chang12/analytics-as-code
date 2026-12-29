requirements.txt 의 library 를 취약점이 고쳐진 version 으로 올린다

Dependabot 의 open alert 이 가리키는 library 를 고쳐진 version 이상으로 올리고, 올린 version 에서도 app 이 전과 같이 응답하게 한다. python 은 README 의 3.10 그대로다.

첫 commit 은 이것을 확인하는 test 다. BigQuery 의 credential 없이 돈다.

```
uv run --no-project --python 3.10 --with-requirements requirements.txt --with pytest pytest
```

- `test_requirements.py`: 옛 `requirements.txt` 에서 13개가 모두 실패한다.
- `test_app.py`: 옛 version 에서는 모두 통과하고, 옛 code 를 고쳐진 version 으로 돌리면 7개 가운데 5개가 실패한다 (page 셋과 `POST /GetDataForColumnChart` 가 500).

🤖 Generated with [Claude Code](https://claude.com/claude-code)
