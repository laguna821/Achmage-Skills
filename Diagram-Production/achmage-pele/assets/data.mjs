// Example calculation shared by generation and tests.
export function completionRate(completed,received){
 if(!Number.isFinite(completed)||!Number.isFinite(received)||received===0)return null;
 if(completed<0||received<0||completed>received)throw new Error('동일 코호트 완료/접수 값이 유효하지 않습니다.');
 return Math.round(completed/received*1000)/10;
}
