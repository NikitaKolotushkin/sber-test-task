#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import json
import re
import time
import requests


CREATE_URL = 'https://api.gen-api.ru/api/v1/networks/gemini-2-5-flash'
GET_RESULT_URL = 'https://api.gen-api.ru/api/v1/request/get'


def extract_json(text):
    if not text or not isinstance(text, str): 
        return None
    
    try:
        match = re.search(r'(\{.*\})', text, re.DOTALL)
        if match: 
            return json.loads(match.group(1))
        return json.loads(text)
    
    except: 
        return None


def poll_result(request_id, headers):
    url = f'{GET_RESULT_URL}/{request_id}'
    print(f'Ожидание ответа (ID: {request_id})')
    
    for _ in range(30):
        time.sleep(3)
        try:
            res = requests.get(url, headers=headers)
            if res.status_code == 200:
                data = res.json()
                status = data.get('status')
                
                if status == 'success':
                    return data.get('output') or data.get('result') or data.get('message')
                
                elif status == 'error':
                    print(f'[!] Ошибка: {data.get('error')}')
                    return None
            
            else:
                print(f'HTTP статус {res.status_code}')
        
        except Exception as e:
            print(f'[!] Ошибка сети: {e}')
            
    return None


def call_genapi_llm(messages, api_token, temperature=0.1):
    headers = {
        'Content-Type': 'application/json',
        'Accept': 'application/json',
        'Authorization': f'Bearer {api_token}'
    }

    payload = {
        'model': 'gemini-2.5-flash-preview-04-17:thinking',
        'messages': messages,
        'sync': True,
        'temperature': temperature
    }

    try:
        res = requests.post(CREATE_URL, json=payload, headers=headers, timeout=60)
        
        if res.status_code != 200:
            print(f'[!] Ошибка API при создании: {res.status_code} - {res.text}')
            
            return None

        data = res.json()
        status = data.get('status')
        
        if status == 'success':
            output = data.get('output') or data.get('result')
        
        else:
            req_id = data.get('request_id')
            
            if not req_id: 
                return None
            
            output = poll_result(req_id, headers)

        if output:
            if isinstance(output, list) and len(output) > 0:
                output = output[0]
            
            if isinstance(output, dict):
                if 'choices' in output and len(output['choices']) > 0:
                    output = output['choices'][0]['message']['content']
                
                elif 'message' in output and isinstance(output['message'], dict) and 'content' in output['message']:
                    output = output['message']['content']
                
                elif 'content' in output:
                    output = output['content']

            return str(output)
        
        else:
            print('[!] Получены пустые данные')

    except Exception as e:
        print(f'[!] Исключение при отправке запроса: {e}')
        
    return None


def agent_parser(user_prompt, api_token):
    system_instruction = """
    [instruction][non-context]
    В квадратных скобках (тэгах) даны блоки, которые следует воспринимать согласно наименованию тэга. Важно, что по ходу текста я буду периодически на них ссылаться и возвращаться к ним просто упомянув тэг.

    [Role]
    Ты - агент-парсер. Твоя задача — изучить запрос пользователя и вернуть строго валидный JSON.

    [Format]
    - Результат отдай СТРОГО в формате JSON без какого-либо лишнего текста:
    {
        "target_month": "месяц.год" (например, "февраль.2026" - строго русское название месяца строчными буквами, точка, 4 цифры года),
        "metrics": [
            {"name": "название_ряда", "agg_type": "sum" или "avg"}
        ]
    }
    
    Доступные названия рядов:
    - "Выдано кредитов, тыс. шт" (для количества выдач в штуках). Для этого ряда всегда пиши agg_type="sum".
    - "Средний чек, млн. руб." (для среднего чека). Для этого ряда всегда пиши agg_type="avg".
    - "Выдано кредитов, млрд. руб." (для объема выдач в рублях). Для этого ряда всегда пиши agg_type="sum".
    """
    
    messages = [
        {'role': 'system', 'content': system_instruction},
        {'role': 'user', 'content': f'Запрос пользователя: {user_prompt}'}
    ]
    
    raw_response = call_genapi_llm(messages, api_token, temperature=0.1)
    
    parsed_json = extract_json(raw_response)
    
    if not parsed_json:
        raise ValueError(f'Не удалось извлечь JSON. Ответ модели: {raw_response}')
        
    return parsed_json
