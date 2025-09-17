# AWS Cognito 및 Amplify를 이용한 로그인 시스템 구성도 (상세)

이 문서는 `Draft_2nd` 디렉터리에 구현된 AWS Cognito와 Amplify를 활용한 사용자 인증 시스템의 아키텍처와 데이터 흐름을 기술적으로 상세히 설명합니다.

## 1. 핵심 구성 요소

| 구성 요소 | 기술 스택 | 주요 역할 | 관련 경로 |
| --- | --- | --- | --- |
| **프론트엔드** | React, TypeScript, Vite, AWS Amplify UI | 사용자 인터페이스(로그인/회원가입 폼) 제공, Amplify SDK를 통해 Cognito와 통신 | `frontend/client-portal/` |
| **인증 서비스** | AWS Cognito | 사용자 디렉토리(User Pool) 관리, 회원가입, 로그인, 토큰 발급 및 검증 | AWS Cloud |
| **백엔드 API** | Node.js, Express | JWT 기반의 인증된 요청을 처리하고 비즈니스 로직 수행 | `Dev/backend/api/` |
| **호스팅/배포** | AWS Amplify Hosting (추정) | 프론트엔드 애플리케이션의 빌드, 배포 및 호스팅 | AWS Cloud |

---

## 2. AWS 서비스 상세 설명

이 시스템의 인증 아키텍처는 AWS Cognito와 AWS Amplify라는 두 가지 핵심 AWS 서비스를 중심으로 구축되었습니다.

### 2.1. AWS Cognito (심층 분석)

Amazon Cognito는 단순한 사용자 인증을 넘어, 완전한 ID 관리 솔루션을 제공합니다.

-   **사용자 풀 (User Pools)**: 핵심적인 사용자 디렉터리 서비스입니다.
    -   **보안 인증**: 비밀번호가 네트워크를 통해 평문으로 전송되는 것을 방지하기 위해 **SRP(Secure Remote Password) 프로토콜**을 기본적으로 사용하여 인증 과정을 처리합니다. 이는 중간자 공격(Man-in-the-middle)의 위험을 크게 줄입니다.
    -   **연합 인증 (Federation)**: Google, Facebook, Apple과 같은 소셜 ID 공급자(IdP) 및 SAML/OIDC 기반의 엔터프라이즈 IdP와 연동하여 사용자가 기존 계정으로 로그인할 수 있게 합니다.
    -   **다단계 인증 (MFA)**: SMS 또는 TOTP(시간 기반 일회용 암호) 앱(예: Google Authenticator)을 통한 다단계 인증을 강제하거나 선택적으로 적용하여 보안을 강화할 수 있습니다.
    -   **사용자 지정 속성**: 기본 속성(이름, 이메일 등) 외에, 애플리케이션에 필요한 사용자 지정 속성(예: `user_role`, `department`)을 정의하고 저장할 수 있습니다.
    -   **Lambda 트리거**: 인증 흐름의 주요 지점(가입 전, 인증 후, 메시지 발송 전 등)에서 Lambda 함수를 호출하여 워크플로우를 사용자 지정할 수 있습니다. 예를 들어, `Pre-signup` 트리거를 사용해 특정 도메인의 이메일만 가입을 허용하거나, `Post-confirmation` 트리거로 가입한 사용자 정보를 별도의 데이터베이스에 동기화할 수 있습니다.

-   **자격 증명 풀 (Identity Pools)**: 인증된 사용자에게 AWS 서비스 접근 권한을 부여하는 중개자 역할을 합니다.
    -   **토큰 교환 및 STS 연동**: 사용자가 Cognito User Pool이나 외부 IdP(Google 등)를 통해 인증받고 받은 JWT를 자격 증명 풀에 전달합니다. 자격 증명 풀은 이 토큰을 AWS STS(Security Token Service)에 제시하고, STS는 해당 사용자의 역할(Role)에 맞는 **임시 AWS 자격 증명(Access Key ID, Secret Access Key, Session Token)**을 발급합니다.
    -   **세분화된 권한 제어**: 인증된 사용자와 인증되지 않은(Guest) 사용자에게 각각 다른 IAM 역할을 할당하여 AWS 리소스(예: 특정 S3 버킷의 특정 폴더)에 대한 접근 권한을 차등적으로 부여할 수 있습니다.

### 2.2. AWS Amplify (심층 분석)

AWS Amplify는 단순한 라이브러리 모음을 넘어, 클라우드 백엔드 개발 및 운영을 자동화하는 프레임워크입니다.

-   **Amplify 라이브러리 (Libraries)**: 모듈식으로 구성되어 필요한 기능만 가져와 사용할 수 있습니다.
    -   `Auth`: Cognito를 사용한 사용자 인증(가입, 로그인, MFA, 비밀번호 재설정 등)을 처리합니다.
    -   `API`: AWS AppSync(GraphQL) 또는 API Gateway(REST)로 생성된 API와 상호 작용합니다.
    -   `Storage`: Amazon S3를 사용하여 파일을 안전하게 업로드, 다운로드 및 관리합니다.
    -   `DataStore`: 오프라인 상태에서도 데이터를 사용하고 온라인이 되면 자동으로 클라우드(DynamoDB)와 동기화하는 영구 스토리지 엔진입니다.

-   **Amplify CLI**: `amplify add auth`와 같은 명령을 실행하면, CLI는 일련의 질문을 통해 요구사항을 파악하고, 이를 바탕으로 Cognito User Pool 및 Identity Pool을 생성하고 구성하는 **AWS CloudFormation 템플릿**을 자동으로 생성 및 배포합니다. 개발자는 복잡한 클라우드 리소스 구성을 직접 할 필요가 없습니다.

-   **Amplify 호스팅 (Hosting)**: 정적 웹사이트 및 풀스택 서버리스 앱을 위한 완전 관리형 CI/CD 및 호스팅 서비스입니다.
    -   **원자적 배포 (Atomic Deployments)**: 배포가 완료될 때까지 기존 버전이 유지되므로, 배포 중단으로 인한 서비스 장애가 발생하지 않습니다.
    -   **Pull Request 미리보기**: GitHub 등과 연동하여 각 Pull Request마다 고유한 URL로 앱을 배포하여 변경 사항을 프로덕션에 병합하기 전에 시각적으로 테스트할 수 있습니다.
    -   **사용자 지정 도메인 및 SSL**: 손쉽게 사용자 지정 도메인을 연결하고 무료로 SSL/TLS 인증서를 자동 발급 및 갱신할 수 있습니다.

---

## 3. 인증 흐름도 (Authentication Flow)

```mermaid
graph TD
    subgraph "사용자 브라우저"
        A[사용자]
        B[프론트엔드 (React + Amplify UI/SDK)]
    end

    subgraph "AWS Cloud"
        C[AWS Cognito User Pool]
        D[백엔드 API (Express on EC2/ECS)]
    end

    A -- "1. 로그인 정보 입력 (ID/PW)" --> B
    B -- "2. 인증 요청 (HTTPS, SRP 프로토콜 사용)" --> C
    C -- "3. 자격 증명 확인 및 처리" --> C
    C -- "4. JWT 발급 (ID/Access/Refresh Token)" --> B
    B -- "5. 토큰 저장 (LocalStorage) 및 세션 관리" --> B
    
    B -- "6. 보호된 API 요청 (Authorization: Bearer <Access Token>)" --> D
    D -- "7. JWT 유효성 검증 (JWKS 사용)" --> C
    C -- "8. 검증 결과 반환" --> D
    D -- "9. 유효한 토큰일 경우, 로직 처리 후 데이터 반환" --> B
    B -- "10. 인증된 사용자에게 맞는 화면 표시" --> A
```

---

## 4. 단계별 상세 기술 설명

1.  **사용자 로그인 시도**: 사용자가 로그인 UI에서 자격 증명을 입력합니다.

2.  **Amplify SDK 호출**: `Auth.signIn()`이 호출되면 Amplify 라이브러리는 SRP 프로토콜에 따라 몇 차례의 계산을 거쳐 비밀번호 원본이 아닌 암호화된 값을 Cognito API 엔드포인트로 HTTPS를 통해 안전하게 전송합니다.

3.  **Cognito 인증**: Cognito 서비스는 저장된 사용자 정보와 SRP 계산 결과를 비교하여 사용자를 인증합니다.

4.  **JWT 발급**: 인증 성공 시, Cognito는 암호화 서명된 JWT를 발급합니다. 각 토큰은 Header, Payload, Signature로 구성됩니다.
    -   **ID Token Payload**: `sub`(사용자 고유 ID), `aud`(앱 클라이언트 ID), `iss`(발급자: Cognito User Pool 주소), `exp`(만료 시간), `email`, `name` 등 사용자 식별 정보를 포함합니다.
    -   **Access Token Payload**: `scope`(접근 범위), `client_id`, `iss`, `exp` 등을 포함하며, API 접근 권한 부여에 중점을 둡니다. `token_use` 클레임 값이 `access`로 설정됩니다.

5.  **토큰 저장**: Amplify SDK는 이 토큰들을 브라우저의 `LocalStorage`에 저장하여 페이지를 새로고침해도 로그인 상태가 유지되도록 합니다.

6.  **보호된 API 요청**: 프론트엔드는 Axios나 Fetch 같은 HTTP 클라이언트를 사용하여 API를 호출할 때, `Authorization` 헤더에 `Bearer ${accessToken}` 형식으로 Access Token을 첨부합니다.

7.  **백엔드 토큰 검증 (매우 중요)**: 백엔드 API(Express 미들웨어 등)는 API를 보호하기 위해 다음과 같은 엄격한 검증 절차를 수행해야 합니다.
    1.  **JWKS(JSON Web Key Set) 가져오기**: Cognito User Pool의 공개 키 세트가 포함된 JWKS 파일을 다운로드하여 캐싱합니다. 이 파일은 `https://cognito-idp.{region}.amazonaws.com/{userPoolId}/.well-known/jwks.json` 엔드포인트에서 제공됩니다.
    2.  **서명 검증**: 수신된 Access Token의 헤더에서 `kid`(Key ID)를 확인하고, JWKS에서 해당 `kid`를 가진 공개 키(Public Key)를 찾습니다. 이 공개 키를 사용하여 토큰의 서명이 유효한지(즉, Cognito가 발급한 것이 맞는지) 검증합니다. Node.js에서는 `jsonwebtoken`, `jwks-rsa`와 같은 라이브러리가 이 과정을 간소화해줍니다.
    3.  **클레임(Claims) 검증**: 서명이 유효하더라도, 토큰의 내용을 신뢰할 수 있는지 확인해야 합니다.
        -   `iss` (Issuer): 토큰 발급자가 나의 Cognito User Pool이 맞는지 확인합니다.
        -   `exp` (Expiration Time): 토큰이 만료되지 않았는지 확인합니다.
        -   `token_use`: 토큰의 용도가 `access`가 맞는지 확인합니다. (ID Token이 아닌 Access Token인지 확인)

8.  **검증 결과 확인**: 위의 모든 검증을 통과해야만 해당 요청을 유효한 것으로 간주합니다. 하나라도 실패하면 `41 Unauthorized` 에러를 즉시 반환합니다.

9.  **데이터 처리 및 반환**: 유효한 요청임이 확인되면, API는 비즈니스 로직을 실행하고 결과를 클라이언트에 반환합니다.

10. **UI 업데이트**: 프론트엔드는 API로부터 받은 데이터를 사용하여 UI를 렌더링합니다.
