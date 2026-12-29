from typing import Optional

from pydantic import BaseModel

import config


class Step(BaseModel):
    name: str
    value: Optional[int] = None
    value_prev: Optional[int] = None
    value_init: Optional[int] = None
    idx: Optional[int] = None

    def get_table_id(self) -> str:
        return f'{config.DATASET_ID}.{self.name}'
