import http from "k6/http";
import { check } from "k6";

const queries = ["휴가는 며칠 쓸 수 있어요?", "월급 언제 들어와요?", "점심시간은 언제예요?"];

export const options = {
  vus: 20,          
  duration: "30s",  
};

export default function () {
  const q = queries[Math.floor(Math.random() * queries.length)];
  const res = http.get(`http://localhost:8000/search?q=${encodeURIComponent(q)}&k=3`);
  check(res, { "status 200": (r) => r.status === 200 });
}
