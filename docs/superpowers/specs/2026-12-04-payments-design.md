# 결제 준비 설계서 (크레딧 구매)

- 작성: 2026-12-04, 개발팀(기획실 요청)
- 성격: 코드가 아니라 설계다. 사업자등록·통신판매업 신고가 끝나야 실제 결제를 열 수 있으므로, 그때 바로 붙일 수 있게 미리 정한다.
- 함께 볼 문서: 로드맵 `docs/company/roadmap.md`(Phase 2 첫 일 = 결제), 법무 안내서 `docs/company/legal/2026-12-04-business-registration-guide.md`(등록·신고 순서, 하단 표기), 현재 DB `supabase/migrations/`(profiles.credits, credit_ledger, create_job, app_flags.beta).
- **★ 대표 결정** 표시가 붙은 곳은 추천과 함께 대표가 고른다.
- 수수료 숫자는 2026-12-04에 공식 페이지와 PG 비교 글에서 확인한 값이다. 계약 직전에 다시 확인한다.

## 1. 목표와 범위
- 목표: **첫 1원.** 사용자가 크레딧을 사고, 곡을 처리할 때 1크레딧씩 쓴다. 지금 있는 크레딧·원장 구조를 그대로 쓴다.
- 범위: 국내 카드·간편결제(토스페이·카카오페이·네이버페이 등) 단건 결제, 결제 승인·웹훅·크레딧 적립, 환불, 결제 내역 화면.
- 범위 밖(나중): 정기결제(구독), 해외 카드·해외 결제, 유료 영구 보관함, 세금계산서 자동 발행, 쿠폰.

## 2. 크레딧 상품 구성 ★ 대표 결정
기준: 1곡 = 1크레딧(지금 구조). 카드사 심사 규칙상 **충전형 서비스는 1일 5만 원 미만**이어야 한다(토스페이먼츠 심사 체크리스트). 그래서 가장 큰 상품도 5만 원 아래로 둔다.

| 안 | 구성 | 장점 | 단점 |
|---|---|---|---|
| **A. 곡 묶음(선불 크레딧)** (추천) | 3곡 2,900원 / 10곡 7,900원 / 30곡 19,900원. 유효기간 1년, 안 쓴 크레딧은 7일 안 전액·그 뒤 남은 비율만큼 환불 | 지금 크레딧 구조 그대로. 많이 쓸수록 싸다. 합창단·성가대처럼 한 번에 여러 곡 하는 사람에게 맞음 | 선불 충전형이라 PG 심사가 건별 결제보다 까다로울 수 있다. 환불 규칙을 약관에 정확히 적어야 한다 |
| B. 곡마다 바로 결제 | 1곡 990원, 결과 화면에서 "이 곡 받기" 결제 | 심사에 가장 유리(건별 즉시결제). 남은 크레딧·환불 계산이 없다 | 수수료 비중이 큼(990원에 3.4%+VAT ≈ 37원). 여러 곡에 매번 결제창. 지금 크레딧 구조와 어긋남 |
| C. 기간 이용권 | 7일 무제한 4,900원 / 30일 무제한 12,900원(동시 대기 3곡 유지) | 이해 쉬움. Beta 무제한 경험과 이어짐 | GPU 1대라 많이 쓰는 사람이 대기열을 막는다. 사실상 구독과 비슷해 해지·환불 규칙이 복잡 |

- 추천: **A**. 무료 체험은 가입(구글 로그인) 때 2크레딧(지금 트리거 그대로) — Beta 종료 시점에 맞춰 정한다.
- 가격 숫자는 자리표시다. Gaudio 등 비교 서비스 가격과 우리 처리 시간(곡당 약 1~2분 GPU)을 보고 대표가 정한다. ★
- 무료 크레딧과 유료 크레딧을 원장에서 구분한다(환불은 유료분만).

## 3. 결제사 비교 ★ 대표 결정

| 항목 | 토스페이먼츠 직접 | 포트원(+ NHN KCP 또는 나이스페이) | 카페24·아임웹 등 호스팅사 PG |
|---|---|---|---|
| 카드 수수료(일반 등급) | 3.4% + VAT | 3.2% + VAT(비교 글 기준) | 호스팅사 정책 |
| 가입비 | 22만 원(1회) | PG별 약 20만 원, 포트원 추천 패키지면 면제 프로모션 | - |
| 연 관리비 | 11만 원 | KCP·나이스 면제(비교 글 기준) | - |
| 연동 도구 비용 | 없음 | 포트원 연동 요금 별도(공개 가격표 확인 못 함, 도입 문의) | - |
| 정산 | 평균 5일 이내 | 카드 D+3~7 | - |
| 영세·중소 우대 | 국세청 명단 기준 자동 적용·환급 | PG별 동일 제도 | - |
| 개발 | 문서·테스트 키가 좋다. 결제위젯 하나로 카드·간편결제 | PG를 바꾸거나 여럿 붙이기 쉽다. 해외 결제(Phase 3) 확장이 쉬움 | 우리 Next.js와 맞지 않음 |
| 웹훅 | `PAYMENT_STATUS_CHANGED`, 서명 헤더(HMAC-SHA256) | 포트원 웹훅(V2) | - |

- 계좌이체 2.0%(최저 200원), 가상계좌 건당 400원, 휴대폰 디지털 콘텐츠 7.0%(토스 기준). **휴대폰 결제는 수수료가 높아 처음엔 끈다.**
- 영세 등급이 되면 카드 수수료는 크게 낮아진다(카드사 0.5% 안팎 + PG 마진). 첫해는 매출이 작아 해당될 가능성이 크다.
- 추천: **토스페이먼츠 직접.** PG 하나만 쓰는 동안은 중간 도구가 없는 편이 단순하고, 정산이 빠르고, 테스트 키로 사업자등록 전에도 연동을 끝내 둘 수 있다. 연 고정비 11만 원은 감수. 해외 결제를 붙일 때(Phase 3) 포트원이나 해외 판매 대행(Paddle·Lemon Squeezy 등, 수수료 약 5%+α, 확인 필요)을 다시 본다.
- 심사 요건(공통): 사업자등록증, 통신판매업 신고번호(없으면 국민카드 심사 제외), 사이트 하단에 상호·대표자·주소·전화·이메일·사업자등록번호·통신판매업 신고번호, **지금 바로 살 수 있는 상품 1개 이상과 화면 가격 = 결제 금액**, 환불 정책 게시, 결제 경로(회원 전용이면 심사용 테스트 계정). 카드사 심사는 계약 뒤 최대 10~14영업일.
- 선불 충전형은 PG가 환불·미제공 위험을 더 따진다. 상품 페이지에 "크레딧 유효기간, 환불 기준, 1곡 = 1크레딧"을 분명히 쓴다.

## 4. 결제 흐름 (토스페이먼츠 기준)
```
[가격 화면] 상품 고름 → 서버 액션 create_order: orders에 pending 행(주문번호 = 무작위 uuid, 금액·크레딧은 서버가 상품표에서 정함)
→ 결제위젯 requestPayment(orderId, amount, successUrl=/pay/success, failUrl=/pay/fail)
→ /pay/success?paymentKey&orderId&amount
   서버: ① orders에서 orderId의 금액과 amount 비교(다르면 거절) ② 토스 결제 승인 API 호출(시크릿 키, 서버에서만)
        ③ 승인 성공 → RPC grant_order(order_id, payment_key, raw): 한 트랜잭션에서 orders=paid, profiles.credits += n, credit_ledger(+n, 'purchase', order_id)
→ 화면: "크레딧 n개가 들어왔습니다"
[웹훅] /api/payments/webhook: 서명 검증(tosspayments-webhook-signature, 5분 넘은 요청 버림) → 토스 결제 조회 API로 상태 재확인
   → DONE인데 아직 pending이면 grant_order(사용자가 success 화면 전에 창을 닫은 경우)
   → CANCELED/PARTIAL_CANCELED면 orders 상태만 맞춤(크레딧 회수는 환불 RPC가 함)
```
원칙:
- **금액과 크레딧 수는 서버만 정한다.** 브라우저가 보낸 amount는 비교용일 뿐이다.
- **적립은 한 번만.** `grant_order`는 `status = 'pending'`일 때만 바꾸고, `credit_ledger`에 `(order_id, reason)` 유일 제약을 둔다. success 화면과 웹훅이 동시에 와도 한 번만 들어간다.
- 웹훅 중복은 본문의 `eventId`로 거른다(전송 ID는 재전송마다 바뀐다).
- 시크릿 키·웹훅 보안 키는 Vercel 환경 변수(서버 전용). 승인·조회 API 경로와 인증 형식은 구현 때 토스 문서에서 다시 확인한다.
- 결제는 **로그인 계정**에서만 한다. ★ 지금 Beta는 익명 계정이다. 추천: 결제 버튼에서 구글 로그인으로 익명 계정을 연결(link identity)해 크레딧과 작업 기록을 잃지 않게 한다. 익명 상태로 산 크레딧은 브라우저를 지우면 잃기 때문이다.

### 환불
- 안 쓴 유료 크레딧: 사용자가 요청 → 대표가 `/admin`에서 승인 → 서버가 토스 결제 취소 API(부분 취소 가능) → RPC `refund_order`: credits -= 환불 크레딧(0 아래로 못 내림), ledger(-n, 'purchase_refund').
- 처리 실패: 지금처럼 크레딧을 돌려준다(돈이 아니라 크레딧). 
- 전자상거래법 청약철회(7일)와 디지털 콘텐츠 예외(사용 시작 시 철회 제한, 사전 고지 필요), 크레딧 유효기간, 선불 크레딧이 전자금융거래법상 선불전자지급수단에 해당하는지(자사 서비스에만 쓰면 보통 해당 없음)는 **법무 확인** 후 약관에 넣는다.

## 5. DB 테이블 초안
```sql
-- 상품은 코드(web/src/lib/products.ts)와 DB에 같이 둔다. 금액 검증은 DB 값을 기준으로 한다.
create table public.products (
  id text primary key,                -- 'pack3', 'pack10', 'pack30'
  name text not null,
  credits int not null check (credits > 0),
  price_krw int not null check (price_krw > 0 and price_krw < 50000),  -- 충전형 1일 5만 원 미만 규칙
  active boolean not null default true
);

create table public.orders (
  id uuid primary key default gen_random_uuid(),   -- 토스 orderId로 그대로 쓴다
  user_id uuid not null references auth.users (id),  -- 결제 기록은 법정 보관(전자상거래법 5년) → cascade 하지 않음 ★ 탈퇴 시 처리 법무 확인
  product_id text not null references public.products (id),
  amount_krw int not null,
  credits int not null,
  status text not null default 'pending' check (status in ('pending','paid','failed','canceled','partial_refunded','refunded')),
  payment_key text unique,
  method text,                       -- 카드, 간편결제 종류
  refunded_credits int not null default 0,
  raw jsonb,                         -- 승인 응답(카드번호 등 민감값은 저장 전에 뺀다)
  created_at timestamptz not null default now(),
  paid_at timestamptz
);
create table public.payment_events (  -- 웹훅 중복 방지·감사 기록
  event_id text primary key,
  order_id uuid references public.orders (id),
  type text not null,
  received_at timestamptz not null default now()
);
-- credit_ledger: order_id 열 추가, reason에 'purchase','purchase_refund' 추가,
-- unique (order_id, reason) where order_id is not null
```
- RLS: 사용자는 자기 `orders`만 읽기. 쓰기는 전부 security definer RPC(`create_order`, `grant_order`, `refund_order`)이고 `grant_order`·`refund_order`는 service_role만(서버 라우트가 service 키로 부름).
- 크레딧 차감은 지금 `create_job`이 이미 한다(Beta 스위치가 꺼지면 차감). 결제를 열 때 `app_flags.beta = false`로 바꾸면 된다.

## 6. 화면
- `/pricing`(한국어·영어): 상품 3개, 1곡 = 1크레딧, 유효기간·환불 기준 링크.
- 작업 화면 크레딧 표시 옆 "충전". 크레딧이 0이면 업로드 대신 충전 안내.
- `/pay/success`, `/pay/fail`, 내 결제 내역(금액·날짜·남은 크레딧·환불 요청 버튼).
- 사이트 하단 사업자 정보(법무 안내서 8장), 약관에 유료 서비스·환불 조항 추가.

## 7. 사업자등록 뒤 연결 순서
| 순서 | 할 일 | 누가 | 기다림 |
|---|---|---|---|
| 0 | (지금 가능) 토스 테스트 키로 결제위젯·승인·웹훅·적립·환불 구현, 테스트 키로 끝까지 시험. `products` 가격은 자리표시 | 개발 | 없음 |
| 1 | 홈택스 사업자등록 | 대표 | 보통 며칠 |
| 2 | 토스페이먼츠 가입·계약, 구매안전서비스 이용 확인증 받기 | 대표 | |
| 3 | 정부24 통신판매업 신고 | 대표 | 약 3영업일 |
| 4 | 사이트 하단 사업자 정보·약관(유료·환불)·처리방침(결제 정보 위탁: 토스페이먼츠) 반영, `/pricing` 공개 | 개발·법무 | |
| 5 | 카드사 심사 | PG | 최대 10~14영업일 |
| 6 | 라이브 키로 교체(Vercel 환경 변수), 대표 카드로 실제 1건 결제·환불 시험 | 대표·개발 | |
| 7 | Beta 종료 공지 → `app_flags.beta = false` → 결제 오픈. **첫 1원** | 대표 | 공지 기간 ★ |
- 결제 전에 할 일(이미 정해진 것): Supabase 서울 리전 이전(결정 2026-12-03), 모델 라이선스 확정.
- 법무 안내서 기준 등록부터 카드 결제 가능까지 3~4주.

## 8. 대표 결정 목록
1. 상품 구성: A 곡 묶음(추천) / B 곡마다 결제 / C 기간 이용권, 그리고 가격 숫자.
2. 결제사: 토스페이먼츠 직접(추천) / 포트원 + KCP·나이스.
3. 결제는 로그인 계정만(추천: 익명 계정을 구글 계정에 연결해 기록 유지).
4. Beta 종료 시점과 공지 기간, 기존 Beta 사용자에게 무료 크레딧을 줄지.
5. 유효기간 1년·환불 기준(법무 확인 뒤).

## 9. 테스트(구현 때)
- DB: `grant_order` 두 번 불러도 적립 한 번, 금액 다르면 거절, 남의 주문 못 읽음, 사용자가 `grant_order` 못 부름(`verify:rls`에 추가).
- 웹: 서명 검증(맞음·틀림·5분 초과), 금액 비교, 상품표 검증(5만 원 미만), 결제 성공·실패 화면(Vitest).
- 테스트 키로 실제 결제 흐름 끝까지(성공, 창 닫기 → 웹훅 적립, 부분 환불).

## 출처
- 토스페이먼츠 이용요금: https://www.tosspayments.com/about/fee
- 토스페이먼츠 카드사 심사 체크리스트: https://www.tosspayments.com/blog/articles/53711
- 토스페이먼츠 웹훅 이벤트: https://docs.tosspayments.com/reference/using-api/webhook-events
- 포트원 PG 비교(2025-12 작성, 포트원 홍보 글): https://blog.portone.io/opi_pg-comparison2026/
- 포트원 선불 충전형 심사 관련(사주 업종 사례): https://blog.portone.io/opi-pg-guide_fortune/
