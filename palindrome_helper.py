#!/usr/bin/env python3
"""回文補助ツール - 単語を逆転させて辞書APIで検索する"""

import io
import sys
import requests

# Windows環境でのUnicode出力対応
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
sys.stdin = io.TextIOWrapper(sys.stdin.buffer, encoding="utf-8")


def is_japanese(text):
    """テキストに日本語文字が含まれるか判定"""
    for ch in text:
        cp = ord(ch)
        # ひらがな, カタカナ, 漢字(CJK統合漢字)
        if (0x3040 <= cp <= 0x309F or
            0x30A0 <= cp <= 0x30FF or
            0x4E00 <= cp <= 0x9FFF):
            return True
    return False


def reverse_string(text):
    """文字列を逆転する"""
    return text[::-1]


def search_english(word):
    """英語辞書APIで単語を検索（完全一致）"""
    url = f"https://api.dictionaryapi.dev/api/v2/entries/en/{word}"
    try:
        resp = requests.get(url, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            meanings = []
            for entry in data:
                for meaning in entry.get("meanings", []):
                    part = meaning.get("partOfSpeech", "")
                    for defn in meaning.get("definitions", [])[:1]:
                        meanings.append(f"  [{part}] {defn['definition']}")
            return {"found": True, "meanings": meanings}
        return {"found": False, "meanings": []}
    except requests.RequestException:
        return {"found": False, "meanings": [], "error": True}


def search_japanese(word):
    """Jisho APIで日本語の単語を検索"""
    results = {"exact": [], "partial": []}

    # 完全一致検索
    try:
        url = f"https://jisho.org/api/v1/search/words?keyword={word}"
        resp = requests.get(url, timeout=10)
        if resp.status_code == 200:
            data = resp.json().get("data", [])
            for entry in data:
                japanese = entry.get("japanese", [{}])
                for jp in japanese:
                    reading = jp.get("reading", "")
                    kanji = jp.get("word", "")
                    if reading == word or kanji == word:
                        senses = entry.get("senses", [])
                        gloss = ""
                        if senses:
                            parts = senses[0].get("english_definitions", [])
                            gloss = ", ".join(parts[:3])
                        display = f"{kanji}({reading})" if kanji else reading
                        results["exact"].append(f"  {display} - {gloss}")
    except requests.RequestException:
        pass

    # 部分一致検索（ワイルドカード）
    try:
        url = f"https://jisho.org/api/v1/search/words?keyword=*{word}*"
        resp = requests.get(url, timeout=10)
        if resp.status_code == 200:
            data = resp.json().get("data", [])
            for entry in data[:10]:
                japanese = entry.get("japanese", [{}])
                for jp in japanese:
                    reading = jp.get("reading", "")
                    kanji = jp.get("word", "")
                    if word in reading or word in (kanji or ""):
                        senses = entry.get("senses", [])
                        gloss = ""
                        if senses:
                            parts = senses[0].get("english_definitions", [])
                            gloss = ", ".join(parts[:3])
                        display = f"{kanji}({reading})" if kanji else reading
                        line = f"  {display} - {gloss}"
                        if line not in results["exact"] and line not in results["partial"]:
                            results["partial"].append(line)
    except requests.RequestException:
        pass

    return results


def process_word(word):
    """単語を処理して結果を表示"""
    word = word.strip()
    if not word:
        return

    reversed_word = reverse_string(word)
    is_palindrome = word == reversed_word
    lang = "ja" if is_japanese(word) else "en"

    print(f"\n{'='*40}")
    print(f"入力:   {word}")
    print(f"逆転:   {reversed_word}")
    print(f"回文:   {'はい' if is_palindrome else 'いいえ'}")
    print(f"言語:   {'日本語' if lang == 'ja' else '英語'}")
    print(f"{'='*40}")

    if is_palindrome:
        print("この単語は回文です！")
        print()
        return

    print(f"\n「{reversed_word}」を辞書で検索中...")

    if lang == "en":
        result = search_english(reversed_word)
        if result.get("error"):
            print("API接続エラー。ネットワークを確認してください。")
        elif result["found"]:
            print(f"\n✓ 「{reversed_word}」は英語の単語として存在します:")
            for m in result["meanings"]:
                print(m)
        else:
            print(f"\n✗ 「{reversed_word}」は英語の単語として見つかりませんでした。")
    else:
        results = search_japanese(reversed_word)
        if results["exact"]:
            print(f"\n✓ 完全一致:")
            for line in results["exact"]:
                print(line)
        else:
            print(f"\n✗ 完全一致する単語は見つかりませんでした。")

        if results["partial"]:
            print(f"\n◇ 部分一致 (「{reversed_word}」を含む単語):")
            for line in results["partial"]:
                print(line)

    print()


def main():
    print("=" * 40)
    print("  回文補助ツール")
    print("  Palindrome Helper")
    print("=" * 40)
    print("単語を入力してください（quit で終了）\n")

    while True:
        try:
            word = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n終了します。")
            break

        if word.lower() in ("quit", "exit", "q"):
            print("終了します。")
            break

        process_word(word)


if __name__ == "__main__":
    main()
