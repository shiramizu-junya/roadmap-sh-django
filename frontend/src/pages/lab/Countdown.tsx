import { API_URL } from "@/api/client";
import { useEffect, useState } from "react";

function CountDown() {
    const [countDown, setCountDown] = useState("");

    useEffect(() => {
        const source = new EventSource(`${API_URL}/lab/countdown`);
        source.onmessage = (event) => {
            if (event.data == "終わり") {
                setCountDown(event.data);
                source.close();
            } else {
                setCountDown(event.data);
            }
        };
        return () => source.close();
    }, []);
    return <div>カウントダウン {countDown}</div>;
}

export default CountDown;
