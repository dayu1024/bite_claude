# -*- coding: utf-8 -*-
import pandas as pd
import requests
import json
import time
from datetime import datetime
import sys
import io
import hmac
import hashlib
import base64
import urllib.parse

# 设置控制台输出编码
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

# 钉钉配置
DINGTALK_SECRET = "SEC6a0ceab0d8551945b6c852a1d8cfdb4a277478dbf88c53643c6a87ff31edfaa4"
DINGTALK_WEBHOOK = "https://oapi.dingtalk.com/robot/send?access_token=4071a071c84dd43faaf661dd157789ee813285784e24f5c0f579de104aa92baf"

def send_dingtalk_message(results):
    """发送测试结果到钉钉群"""
    try:
        # 生成时间戳
        timestamp = str(round(time.time() * 1000))
        
        # 生成签名
        secret_enc = DINGTALK_SECRET.encode('utf-8')
        string_to_sign = '{}\n{}'.format(timestamp, DINGTALK_SECRET)
        string_to_sign_enc = string_to_sign.encode('utf-8')
        hmac_code = hmac.new(secret_enc, string_to_sign_enc, digestmod=hashlib.sha256).digest()
        sign = urllib.parse.quote_plus(base64.b64encode(hmac_code))
        
        # 构建URL
        webhook_url = f"{DINGTALK_WEBHOOK}&timestamp={timestamp}&sign={sign}"
        
        # 统计结果
        total_tests = len(results)
        success_count = sum(1 for r in results if r['报错总结'] == "所有模型测试成功")
        fail_count = total_tests - success_count
        
        # 构建消息内容
        title = "🤖 Claude API连通性测试报告"
        
        # 总体统计
        summary = f"""
📊 **测试概览**
- 测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
- 总测试账户: {total_tests}个
- ✅ 成功连接: {success_count}个 
- ❌ 连接失败: {fail_count}个
- 🎯 成功率: {(success_count/total_tests*100):.1f}%

---
"""
        
        # 详细结果
        details = "📋 **详细结果**\n"
        for i, result in enumerate(results, 1):
            status_icon = "✅" if result['报错总结'] == "所有模型测试成功" else "❌"
            user_name = result['用户名']
            
            if result['报错总结'] == "所有模型测试成功":
                model1_time = result['模型1响应时间(ms)']
                model2_time = result['模型2响应时间(ms)']
                details += f"""{status_icon} **{user_name}**
   • Sonnet4: 成功 ({model1_time}ms)
   • Opus4: 成功 ({model2_time}ms)
   • 端点: {result['模型1端点']}

"""
            else:
                details += f"""{status_icon} **{user_name}**
   • 状态: 连接失败
   • 原因: {result['报错总结']}

"""
        
        # 构建钉钉消息
        message = {
            "msgtype": "markdown",
            "markdown": {
                "title": title,
                "text": f"# {title}\n{summary}{details}"
            }
        }
        
        # 发送消息
        response = requests.post(webhook_url, json=message, timeout=10)
        
        if response.status_code == 200:
            result = response.json()
            if result.get('errcode') == 0:
                print("✅ 钉钉通知发送成功!")
                return True
            else:
                print(f"❌ 钉钉通知发送失败: {result.get('errmsg', '未知错误')}")
                return False
        else:
            print(f"❌ 钉钉通知发送失败: HTTP {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ 钉钉通知发送异常: {e}")
        return False

def read_excel_data(file_path):
    """读取Excel文件中的账户信息"""
    try:
        df = pd.read_excel(file_path)
        print(f"Excel文件读取成功，共有 {len(df)} 行数据")
        print("Excel列名:", df.columns.tolist())
        return df
    except Exception as e:
        print(f"读取Excel文件失败: {e}")
        return None

def test_api_endpoint(base_url, endpoint, api_key, model):
    """测试特定API端点"""
    url = base_url.rstrip('/') + endpoint
    
    # Claude API格式
    headers = {
        'Content-Type': 'application/json',
        'X-API-Key': api_key,
        'anthropic-version': '2023-06-01'
    }
    
    data = {
        "model": model,
        "max_tokens": 200,
        "messages": [
            {
                "role": "user", 
                "content": "你是什么模型，有什么优势?"
            }
        ]
    }
    
    # 如果是OpenAI格式端点，修改请求格式
    if 'chat/completions' in endpoint:
        headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {api_key}'
        }
    
    try:
        start_time = time.time()
        response = requests.post(url, headers=headers, json=data, timeout=20)
        end_time = time.time()
        
        response_time = round((end_time - start_time) * 1000, 2)
        
        if response.status_code == 200:
            try:
                result = response.json()
                # 检查是否有实际的回复内容
                response_text = ""
                if result.get('content') and len(result['content']) > 0:
                    # Claude API格式
                    response_text = result['content'][0].get('text', '')
                elif result.get('choices') and len(result['choices']) > 0:
                    # OpenAI格式
                    response_text = result['choices'][0].get('message', {}).get('content', '')
                
                # 只要有回复内容就算成功（长度大于0）
                if response_text.strip():
                    return {
                        'success': True,
                        'response_time': response_time,
                        'error': None,
                        'endpoint': endpoint,
                        'url': url,
                        'response_text': response_text[:100] + "..." if len(response_text) > 100 else response_text
                    }
                else:
                    return {
                        'success': False,
                        'response_time': response_time,
                        'error': "API返回成功但没有回复内容",
                        'endpoint': endpoint,
                        'url': url,
                        'response_text': str(result)[:100] + "..."
                    }
            except json.JSONDecodeError:
                return {
                    'success': False,
                    'response_time': response_time,
                    'error': f"HTTP 200 但响应不是有效的JSON: {response.text[:100]}...",
                    'endpoint': endpoint,
                    'url': url,
                    'response_text': response.text[:100] + "..."
                }
        else:
            return {
                'success': False,
                'response_time': response_time,
                'error': f"HTTP {response.status_code}: {response.text[:150]}...",
                'endpoint': endpoint,
                'url': url,
                'response_text': response.text[:100] + "..." if response.text else "无响应内容"
            }
            
    except requests.exceptions.Timeout:
        return {
            'success': False,
            'response_time': 20000,
            'error': "请求超时",
            'endpoint': endpoint,
            'url': url,
            'response_text': "超时无响应"
        }
    except Exception as e:
        return {
            'success': False,
            'response_time': 0,
            'error': str(e),
            'endpoint': endpoint,
            'url': url,
            'response_text': "异常错误"
        }

def test_claude_api(base_url, api_key, model, username):
    """测试Claude API连通性，尝试多种端点"""
    
    # 确保base_url不以斜杠结尾，但保留原始路径
    base_url = base_url.rstrip('/')
    
    # 常见的API端点 - 不要移除原URL中的/api部分
    endpoints = [
        '/v1/messages',           # Claude官方格式
        '/api/v1/messages',       # 带api前缀的Claude格式  
        '/v1/chat/completions',   # OpenAI兼容格式
        '/api/v1/chat/completions', # 带api前缀的OpenAI格式
        '/api/anthropic/v1/messages', # 一些代理的格式
        '/anthropic/v1/messages'  # 另一种代理格式
    ]
    
    # 如果原URL已经包含/api，也测试直接在其基础上的端点
    if '/api' in base_url:
        additional_endpoints = [
            '/messages',              # 在现有/api基础上
            '/v1/messages',          # 在现有/api基础上  
            '/chat/completions',     # OpenAI格式在/api基础上
            '/v1/chat/completions'   # OpenAI格式在/api基础上
        ]
        endpoints.extend(additional_endpoints)
    
    best_result = {
        'success': False,
        'response_time': 0,
        'error': "未找到可用的API端点",
        'endpoint': 'N/A',
        'url': base_url
    }
    
    for endpoint in endpoints:
        print(f"    尝试端点: {endpoint}")
        result = test_api_endpoint(base_url, endpoint, api_key, model)
        
        if result['success']:
            print(f"      [OK] 成功！使用端点: {endpoint}")
            print(f"           回复内容: {result.get('response_text', '无内容')}")
            return result
        else:
            print(f"      [FAIL] {result['error'][:60]}...")
            # 保存第一个有响应的错误作为最佳结果
            if result['response_time'] > 0 and best_result['response_time'] == 0:
                best_result = result
    
    return best_result

def main():
    # 读取Excel文件
    excel_file = "账号信息.xlsx"
    df = read_excel_data(excel_file)
    
    if df is None:
        print("无法读取Excel文件，程序退出")
        return
    
    # 需要测试的模型
    models = ["claude-sonnet-4-20250514", "claude-opus-4-1-20250805"]
    
    # 存储测试结果
    results = []
    
    print(f"\n开始测试，时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("-" * 80)
    
    # 只取前5条数据进行测试
    test_data = df.head(5)
    
    for index, row in test_data.iterrows():
        try:
            # 获取数据
            username = str(row.iloc[0]) if len(row) > 0 else "未知用户"
            url = str(row.iloc[1]) if len(row) > 1 else ""
            api_key = str(row.iloc[2]) if len(row) > 2 else ""
            
            print(f"\n测试用户: {username}")
            print(f"原始URL: {url}")
            
            result = {
                '用户名': username,
                'URL': url,
                '模型1结果': '',
                '模型2结果': '',
                '模型1响应时间(ms)': 0,
                '模型2响应时间(ms)': 0,
                '模型1端点': '',
                '模型2端点': '',
                '报错日志': '',
                '报错总结': ''
            }
            
            errors = []
            
            # 测试两个模型
            for i, model in enumerate(models):
                print(f"  测试模型: {model}")
                
                test_result = test_claude_api(url, api_key, model, username)
                
                model_key = f'模型{i+1}结果'
                time_key = f'模型{i+1}响应时间(ms)'
                endpoint_key = f'模型{i+1}端点'
                
                if test_result['success']:
                    result[model_key] = "成功"
                    result[time_key] = test_result['response_time']
                    result[endpoint_key] = test_result['endpoint']
                    print(f"    [成功] {test_result['endpoint']} ({test_result['response_time']}ms)")
                    print(f"          回复: {test_result.get('response_text', '无内容')}")
                else:
                    result[model_key] = "失败"
                    result[time_key] = test_result['response_time']
                    result[endpoint_key] = test_result.get('endpoint', 'N/A')
                    errors.append(f"{model}: {test_result['error']}")
                    print(f"    [失败] 所有端点都失败")
            
            # 汇总错误信息
            if errors:
                result['报错日志'] = '; '.join(errors)
                result['报错总结'] = f"共{len(errors)}个模型测试失败"
            else:
                result['报错总结'] = "所有模型测试成功"
            
            results.append(result)
            
        except Exception as e:
            print(f"处理第{index+1}行数据时出错: {e}")
            results.append({
                '用户名': f"第{index+1}行",
                'URL': "读取失败",
                '模型1结果': "失败",
                '模型2结果': "失败",
                '模型1响应时间(ms)': 0,
                '模型2响应时间(ms)': 0,
                '模型1端点': 'N/A',
                '模型2端点': 'N/A',
                '报错日志': str(e),
                '报错总结': "数据读取失败"
            })
    
    # 保存结果到Excel
    print(f"\n测试完成，时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("-" * 80)
    
    results_df = pd.DataFrame(results)
    output_file = f"API连通性测试结果_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    
    try:
        results_df.to_excel(output_file, index=False, engine='openpyxl')
        print(f"测试结果已保存到: {output_file}")
    except Exception as e:
        print(f"保存Excel文件失败: {e}")
        csv_file = f"API连通性测试结果_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        results_df.to_csv(csv_file, index=False, encoding='utf-8-sig')
        print(f"已保存为CSV文件: {csv_file}")
    
    # 打印汇总结果
    print("\n=== 测试结果汇总 ===")
    for result in results:
        print(f"用户: {result['用户名']}")
        print(f"  模型1: {result['模型1结果']} ({result['模型1响应时间(ms)']}ms) - {result['模型1端点']}")
        print(f"  模型2: {result['模型2结果']} ({result['模型2响应时间(ms)']}ms) - {result['模型2端点']}")
        print(f"  总结: {result['报错总结']}")
        print()
    
    # 发送钉钉通知
    print("\n=== 发送钉钉通知 ===")
    send_dingtalk_message(results)

if __name__ == "__main__":
    main()