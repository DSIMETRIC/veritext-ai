import json
import httpx
from .ports import ModelError

class OllamaProvider:
    def __init__(self, client, model):
        self.client, self.model = client, model

    async def generate(self, instructions, data, schema):
        messages = [
            {'role':'system','content':instructions},
            {'role':'user','content':json.dumps(data, ensure_ascii=False)}
        ]
        try:
            response = await self.client.post('/api/chat', json={
                'model':self.model, 'stream':False, 'format':schema.model_json_schema(),
                'options':{'temperature':0}, 'messages':messages
            })
            response.raise_for_status()
            return schema.model_validate_json(response.json()['message']['content'])
        except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
            raise ModelError('Local model unavailable or invalid response') from exc
