#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import pandas as pd


def load_and_preprocess_data(filepath='data.xlsx'):
    data = pd.read_excel(filepath, header=None)
    data[0] = data[0].astype(str).str.strip()
    data.set_index(0, inplace=True)
    data.dropna(how='all', inplace=True)
    
    return data


def get_prev_month(month_str):
    months = ['январь', 'февраль', 'март', 'апрель', 'май', 'июнь', 'июль', 'август', 'сентябрь', 'октябрь', 'ноябрь', 'декабрь']
    m, y = month_str.split('.')
    idx = months.index(m)

    return f'{months[idx-1]}.{y}' if idx else f'декабрь.{int(y)-1}'


def normalize_month(val):
    if pd.isna(val):
        return ''

    if isinstance(val, pd.Timestamp) or hasattr(val, 'month'):
        months = ['январь', 'февраль', 'март', 'апрель', 'май', 'июнь', 'июль', 'август', 'сентябрь', 'октябрь', 'ноябрь', 'декабрь']
        try:
            return f'{months[val.month - 1]}.{val.year}'
        except:
            pass
    
    return str(val).strip().lower()


def clean_and_convert(series):
    s = series.astype(str).str.replace(',', '.', regex=False).str.replace(r'\s+', '', regex=True)
    
    return pd.to_numeric(s, errors='coerce').dropna()


def calculate_sum_and_growth(data, series_name, target_month):
    prev_month = get_prev_month(target_month)
    
    months_row = data.loc['Месяц'].apply(normalize_month)
    
    mask_target = months_row == target_month.lower()
    mask_prev = months_row == prev_month.lower()
    
    target_vals = clean_and_convert(data.loc[series_name, mask_target])
    prev_vals = clean_and_convert(data.loc[series_name, mask_prev])
    
    target_sum = target_vals.sum()
    prev_sum = prev_vals.sum()
    
    growth_pct = ((target_sum - prev_sum) / prev_sum) * 100 if prev_sum > 0 else 0
        
    return {
        'metric_name': series_name,
        'target_month': target_month,
        'current_value': round(target_sum, 1),
        'prev_value': round(prev_sum, 1),
        'growth_pct': round(growth_pct, 1),
        'agg_type': 'sum'
    }


def calculate_avg_and_growth(data, series_name, target_month):
    prev_month = get_prev_month(target_month)
    
    months_row = data.loc['Месяц'].apply(normalize_month)
    
    mask_target = months_row == target_month.lower()
    mask_prev = months_row == prev_month.lower()
    
    target_vals = clean_and_convert(data.loc[series_name, mask_target])
    prev_vals = clean_and_convert(data.loc[series_name, mask_prev])
    
    target_avg = target_vals.mean() if not target_vals.empty else 0.0
    prev_avg = prev_vals.mean() if not prev_vals.empty else 0.0
    
    growth_pct = ((target_avg - prev_avg) / prev_avg) * 100 if prev_avg > 0 else 0.0
        
    return {
        'metric_name': series_name,
        'target_month': target_month,
        'current_value': round(target_avg, 1),
        'prev_value': round(prev_avg, 1),
        'growth_pct': round(growth_pct, 1),
        'agg_type': 'avg'
    }


def execute_tools(data, parsed_params):
    metrics_results = []
    target_month = parsed_params['target_month']
    
    for metric in parsed_params['metrics']:
        name = metric['name']
        agg_type = metric['agg_type']
        
        if name not in data.index:
            print(f'[!] Ошибка: ряд \'{name}\' не найден')
            continue
            
        res = calculate_sum_and_growth(data, name, target_month) if agg_type == 'sum' else calculate_avg_and_growth(data, name, target_month)
            
        metrics_results.append(res)
    
    return metrics_results
