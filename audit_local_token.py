import os
import re
import sys

# 元宝 macOS 客户端的数据存储路径
# 根据 Cask 定义: ~/Library/Application Support/com.tencent.yuanbao
APP_DATA_PATH = os.path.expanduser("~/Library/Application Support/com.tencent.yuanbao")

# LevelDB 通常存储在 "Local Storage/leveldb" 目录下
LEVELDB_PATH = os.path.join(APP_DATA_PATH, "Local Storage", "leveldb")

def find_tokens_in_file(file_path):
    """
    在二进制文件中搜索敏感 Token 特征
    特征: "hy_token" 或 JWT 格式 (eyJh...)
    """
    found_tokens = []
    try:
        with open(file_path, 'rb') as f:
            content = f.read()
            
            # 策略 1: 搜索包含 "hy_token" 及其后随的字符串
            # 这种简单粗暴的正则可以发现很多未加密的 Key-Value
            # 匹配模式: "hy_token" ... "ey..."
            # 注意: LevelDB 中 key 和 value 可能不直接相邻，但通常很近
            
            # 将二进制转为字符串 (忽略无法解码的部分) 以便正则搜索
            text_content = content.decode('utf-8', errors='ignore')
            
            # 尝试寻找 Token 特征 (Bearer eyJ...)
            # 这是一个典型的 JWT 开头
            jwt_pattern = re.compile(r'eyJh[a-zA-Z0-9\-_]+\.[a-zA-Z0-9\-_]+\.[a-zA-Z0-9\-_]+')
            
            matches = jwt_pattern.findall(text_content)
            for m in matches:
                # 过滤掉太短的误报
                if len(m) > 50:
                    found_tokens.append(m)

            # 策略 2: 专门搜索 "hy_token" 关键词附近的字符
            if "hy_token" in text_content:
                print(f"⚠️  警告: 在文件 {os.path.basename(file_path)} 中发现了明文 'hy_token' 关键词！")

    except Exception as e:
        # print(f"Error reading {file_path}: {e}")
        pass
        
    return found_tokens

def main():
    print(f"🕵️‍♀️  开始审计元宝客户端本地存储安全性...")
    print(f"📂  目标路径: {LEVELDB_PATH}")

    if not os.path.exists(LEVELDB_PATH):
        print(f"❌  未找到目录: {LEVELDB_PATH}")
        print("    可能是元宝未安装，或者版本不同导致的路径差异。")
        return

    all_tokens = set()
    files_scanned = 0

    # 遍历 LevelDB 目录下的所有 .ldb 和 .log 文件
    for root, dirs, files in os.walk(LEVELDB_PATH):
        for file in files:
            if file.endswith((".ldb", ".log")):
                files_scanned += 1
                file_path = os.path.join(root, file)
                tokens = find_tokens_in_file(file_path)
                for t in tokens:
                    all_tokens.add(t)

    print(f"\n✅  扫描完成。共扫描文件: {files_scanned} 个")
    
    if all_tokens:
        print(f"\n🚨  [高危风险] 发现 {len(all_tokens)} 个疑似未加密的 JWT Token (可能包含 hy_token):")
        print("-" * 60)
        for i, token in enumerate(all_tokens):
            # 为了展示安全，只打印前20位和后6位，避免直接暴露完整 Token
            masked_token = f"{token[:20]}...{token[-6:]}"
            print(f"[{i+1}] {masked_token}")
        print("-" * 60)
        print("💡  建议: 客户端应使用 Keychain (macOS) 或 DPAPI (Windows) 对敏感 Token 进行加密存储，而不是明文存入 LocalStorage。")
    else:
        print("\n🛡  未发现明文 JWT Token。本地存储看起来是安全的，或者 Token 未缓存在磁盘上。")

if __name__ == "__main__":
    main()
