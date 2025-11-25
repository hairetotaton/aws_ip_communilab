const { sendNewClientNotification } = require('../notificationService');

const mockSesameClient = {
  send: jest.fn().mockResolvedValue({})
};

jest.mock('@aws-sdk/client-ses', () => {
  return {
    SESClient: jest.fn().mockImplementation(() => mockSesameClient),
    SendEmailCommand: jest.fn().mockImplementation((payload) => payload)
  };
});

describe('notificationService', () => {
  beforeEach(() => {
    mockSesameClient.send.mockClear();
  });

  it('sends onboarding notification with expected payload', async () => {
    const sampleClient = {
      name: 'John Doe',
      email: 'john@example.com',
      phone: '555-0100',
      companyName: 'Example Co',
      jobTitle: 'PM',
      status: 'active',
      createdAt: '2024-01-01T00:00:00Z'
    };

    await sendNewClientNotification(sampleClient);

    expect(mockSesameClient.send).toHaveBeenCalledTimes(1);
    const commandArg = mockSesameClient.send.mock.calls[0][0];

    expect(commandArg.Source).toBe(process.env.ALERT_EMAIL_SENDER);
    expect(commandArg.Destination.ToAddresses).toContain(process.env.ALERT_EMAIL_RECIPIENT);
    expect(commandArg.Message.Subject.Data).toContain(sampleClient.name);
  });

  it('skips send when sender not configured', async () => {
    const original = process.env.ALERT_EMAIL_SENDER;
    delete process.env.ALERT_EMAIL_SENDER;

    await sendNewClientNotification({ name: 'Sample' });
    expect(mockSesameClient.send).not.toHaveBeenCalled();

    process.env.ALERT_EMAIL_SENDER = original;
  });
});
