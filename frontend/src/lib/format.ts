// 金額を「2,980 円」の形にする（API は "2980.00" の文字列で返す）
export function yen(value: string | number): string {
    return `${Number(value).toLocaleString("ja-JP")} 円`;
}

// 日時を「2026/12/24 8:15」の形にする
export function dateTime(value: string): string {
    return new Date(value).toLocaleString("ja-JP", {
        dateStyle: "medium",
        timeStyle: "short",
    });
}
