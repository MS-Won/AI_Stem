// IndexNow: 사이트맵의 공개 주소를 네이버·Bing 등(IndexNow 참여 검색엔진)에 바로 알린다.
// 구글은 IndexNow를 쓰지 않는다(구글은 서치콘솔 색인 요청). 2026-12-27 구글 노출 급감 대응으로 추가.
// 쓰는 법: 배포가 끝난 뒤 `npm run indexnow` (새 페이지·글을 올렸을 때마다).
// 열쇠 파일 public/<KEY>.txt 가 배포돼 있어야 검색엔진이 우리 사이트임을 확인한다.
const SITE = "https://ladidalab.com";
const KEY = "8a8e0a6ed3fe23d8bb1595d5562692c3";

const keyRes = await fetch(`${SITE}/${KEY}.txt`);
const keyText = (await keyRes.text()).trim();
if (!keyRes.ok || keyText !== KEY) {
  console.error(`열쇠 파일이 아직 배포되지 않았습니다 (${keyRes.status}). 배포 뒤 다시 실행하세요.`);
  process.exit(1);
}

const xml = await (await fetch(`${SITE}/sitemap.xml`)).text();
const urlList = [...xml.matchAll(/<loc>([^<]+)<\/loc>/g)].map((m) => m[1]);
if (!urlList.length) {
  console.error("사이트맵에서 주소를 찾지 못했습니다.");
  process.exit(1);
}

const res = await fetch("https://api.indexnow.org/indexnow", {
  method: "POST",
  headers: { "content-type": "application/json; charset=utf-8" },
  body: JSON.stringify({ host: "ladidalab.com", key: KEY, keyLocation: `${SITE}/${KEY}.txt`, urlList }),
});
// 200 = 받음, 202 = 받음(열쇠 확인 대기). 그 밖은 실패.
console.log(`IndexNow ${res.status} — 주소 ${urlList.length}개 알림`);
if (res.status !== 200 && res.status !== 202) {
  console.error(await res.text());
  process.exit(1);
}
