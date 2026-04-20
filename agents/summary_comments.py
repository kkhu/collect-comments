import os
from openai import OpenAI
import json

client = OpenAI(api_key=os.environ.get('LLM_API_KEY'), base_url='https://api.siliconflow.cn/v1')


def ask(question: str):
    response = client.chat.completions.create(
        # model='Pro/deepseek-ai/DeepSeek-R1',
        # model="Qwen/Qwen2.5-72B-Instruct",
        model ='Qwen/Qwen3-8B',
        messages = [
            {'role': 'user', 'content': question}
        ],
        stream=True
    )

    for chunk in response:
        if not chunk.choices:
            continue
        if chunk.choices[0].delta.content:
            print(chunk.choices[0].delta.content, end="", flush=True)
        if chunk.choices[0].delta.reasoning_content:
            print(chunk.choices[0].delta.reasoning_content, end="", flush=True)

if __name__ == "__main__":  
    with open('../db/www.youtube.com/可怕的石油  老高與小茉 Mr & Mrs Gao_2026-04-19_001.json', 'r', encoding='utf-8') as file:
        # print(file)
        data = json.load(file)
        print(type(data), type(data.get('comments', [])))
        comments = []
        for comment in data.get('comments', []):
            comments.append(comment.get('content', ''))
        
        print(comments)
        print(f"共提取 {len(comments)} 条评论")
        print("正在总结评论观点和情绪倾向...")
        question = f"请总结以下评论的主要观点和情绪倾向：\n\n{comments[:50]}"
        ask(question)