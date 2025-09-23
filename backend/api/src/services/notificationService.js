const { SESClient, SendEmailCommand } = require('@aws-sdk/client-ses');

const REGION = process.env.AWS_REGION || 'us-east-1';
const ALERT_EMAIL_RECIPIENT = process.env.ALERT_EMAIL_RECIPIENT || 'chcsh21@kaist.ac.kr';
const ALERT_EMAIL_SENDER = process.env.ALERT_EMAIL_SENDER;

let sesClient;

const getSesClient = () => {
  if (!sesClient) {
    sesClient = new SESClient({ region: REGION });
  }
  return sesClient;
};

const buildClientNotification = (client) => {
  const subject = `[CommuniLab] 새 의뢰인 등록 알림 - ${client.name}`;
  const bodyLines = [
    'CommuniLab 관리자님,',
    '',
    '새로운 의뢰인이 등록되었습니다.',
    '',
    `이름: ${client.name}`,
    `이메일: ${client.email || '-'}`,
    `전화번호: ${client.phone || '-'}`,
    `회사명: ${client.companyName || '-'}`,
    `직책: ${client.jobTitle || '-'}`,
    `상태: ${client.status || '-'}`,
    `등록일: ${client.createdAt ? new Date(client.createdAt).toISOString() : new Date().toISOString()}`,
    '',
    '관리자 대시보드에서 상세 정보를 확인해 주세요.',
    ''
  ];

  return {
    Subject: { Data: subject, Charset: 'UTF-8' },
    Body: {
      Text: { Data: bodyLines.join('\n'), Charset: 'UTF-8' }
    }
  };
};

async function sendNewClientNotification(client) {
  if (!ALERT_EMAIL_SENDER) {
    console.warn('📭 ALERT_EMAIL_SENDER 환경 변수가 설정되지 않아 이메일을 전송하지 않습니다.');
    return;
  }

  if (!ALERT_EMAIL_RECIPIENT) {
    console.warn('📭 ALERT_EMAIL_RECIPIENT 환경 변수가 설정되지 않아 이메일을 전송하지 않습니다.');
    return;
  }

  try {
    const message = buildClientNotification(client);
    const command = new SendEmailCommand({
      Source: ALERT_EMAIL_SENDER,
      Destination: {
        ToAddresses: [ALERT_EMAIL_RECIPIENT]
      },
      Message: message
    });

    await getSesClient().send(command);
    console.log(`📧 새 의뢰인 알림 이메일을 ${ALERT_EMAIL_RECIPIENT} 로 전송했습니다.`);
  } catch (error) {
    console.error('📧 새 의뢰인 알림 이메일 전송 실패:', error);
  }
}

module.exports = {
  sendNewClientNotification
};
