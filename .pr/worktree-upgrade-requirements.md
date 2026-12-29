requirements.txt 의 library 를 취약점이 고쳐진 version 으로 올린다

Dependabot 의 open alert 이 가리키는 library 13개를 고쳐진 version 이상으로 올리고, 올린 version 에서도 app 이 전과 같이 응답하게 한다.

## requirements.txt

app 이 직접 쓰는 library 와 `db-dtypes`, `pandas`, `pyarrow` 를 python 3.10 에서 resolve 되는 최신 version 으로 고르고 (`uv pip compile`), 그 dependency 까지 `==` 로 적었다.

- 새 version 이 더는 필요로 하지 않아 빠진 것: `cachetools`, `rsa`, `sniffio`
- 새로 필요해 들어간 것: `annotated-doc`, `annotated-types`, `cffi`, `cryptography`, `exceptiongroup`, `opentelemetry-api`, `pycparser`, `pydantic-core`, `typing-inspection`, `tzdata`

python 은 README 의 3.10 그대로다.

## code 도 고친 이유

옛 code 를 올린 version 으로 돌리면 page 셋과 `POST /GetDataForColumnChart` 가 500 이다.

- `app.py`: 올린 starlette 의 `TemplateResponse` 는 첫 argument 로 `request` 를 받는다. template 의 context 에는 starlette 가 `request` 를 넣어 주어, 직접 넣던 것은 뺐다.
- `funnel/model/step.py`: pydantic 2 는 default 가 없는 `Optional` field 를 필수로 본다. 전처럼 `name` 만으로 `Step` 을 만들 수 있게 `= None` 을 두었다.

pydantic 2 에서 deprecated 인 `.dict()` 와 `class Config` 는 그대로 동작해서 고치지 않았다. test 에 warning 으로 나온다.

## 확인

```
uv run --no-project --python 3.10 --with-requirements requirements.txt --with pytest pytest
```

20개가 모두 통과한다.

- `test_requirements.py` (13개): alert 이 있는 library 가 고쳐진 version 이상으로 적혀 있다. 옛 `requirements.txt` 에서는 모두 실패한다.
- `test_app.py` (7개): app 을 uvicorn 으로 띄워 page 셋과 api 둘의 응답을 본다. 옛 code 와 옛 version 에서는 모두 통과하고, 옛 code 를 올린 version 으로 돌리면 5개가 실패한다.

따로 옛 app 과 올린 app 을 같은 가짜 BigQuery 에 붙여 같은 request 를 보내 보았다. page 셋의 html, api 둘의 값, BigQuery 로 보낸 sql 이 모두 같았다. 잘못된 입력에는 전과 같이 422 로 답하고, 그 안의 error 글만 pydantic 2 의 것으로 바뀌었다. page 는 이 글을 쓰지 않는다.

진짜 BigQuery 에는 credential 이 없어 붙여 보지 못했다. 진짜 `google-cloud-bigquery` client 에 가짜 HTTP 답을 주어, 보내는 sql 과 돌려받은 row 가 응답이 되는 것까지 확인했다.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
