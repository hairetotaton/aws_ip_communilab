const { query } = require('../config/database');

async function seedSampleData() {
  try {
    console.log('🌱 시드 데이터 삽입 시작...');

    // Insert sample clients
    await query(`
      INSERT INTO communilab.clients (name, email, phone, company_name, job_title, status)
      VALUES 
        ('김철수', 'kim@abccorp.com', '010-1234-5678', 'ABC Corporation', 'IT Manager', 'active'),
        ('이영희', 'lee@xyzltd.com', '010-2345-6789', 'XYZ Ltd', 'Project Manager', 'active'),
        ('박민수', 'park@techstartup.com', '010-3456-7890', 'Tech Startup Inc', 'CTO', 'pending'),
        ('최지영', 'choi@globaltech.com', '010-4567-8901', 'Global Tech Solutions', 'Developer', 'active'),
        ('정상훈', 'jung@innovate.com', '010-5678-9012', 'Innovate Corp', 'CEO', 'verified')
      ON CONFLICT (email) DO NOTHING;
    `);

    // Get client IDs for projects
    const clientsResult = await query('SELECT id, name FROM communilab.clients LIMIT 5');
    const clients = clientsResult.rows;

    // Insert sample projects
    await query(`
      INSERT INTO communilab.projects (client_id, client_name, project_name, status, start_date, deadline, progress, description)
      VALUES 
        ($1, $2, 'Website Redesign', 'in_progress', '2024-01-15', '2024-03-15', 65, 'Complete redesign of corporate website with modern UI/UX'),
        ($3, $4, 'Mobile App Development', 'completed', '2023-11-01', '2024-01-30', 100, 'Native iOS and Android app for customer service'),
        ($5, $6, 'AI Integration', 'pending', '2024-02-01', '2024-05-01', 0, 'Integrate AI chatbot into existing customer support system'),
        ($7, $8, 'E-commerce Platform', 'in_progress', '2024-01-10', '2024-04-10', 45, 'Build comprehensive e-commerce solution'),
        ($9, $10, 'Data Analytics Dashboard', 'in_progress', '2024-02-15', '2024-06-15', 30, 'Business intelligence dashboard with real-time analytics')
    `, [
      clients[0]?.id, clients[0]?.name,
      clients[1]?.id, clients[1]?.name,
      clients[2]?.id, clients[2]?.name,
      clients[3]?.id, clients[3]?.name,
      clients[4]?.id, clients[4]?.name
    ]);

    // Insert sample activities
    await query(`
      INSERT INTO communilab.activities (type, description, related_id, timestamp)
      VALUES 
        ('new_client', 'New client registered: ${clients[0]?.name}', $1, NOW() - INTERVAL '2 hours'),
        ('project_completed', 'Project completed: Mobile App Development', $2, NOW() - INTERVAL '5 hours'),
        ('new_request', 'New project request: AI Integration', $3, NOW() - INTERVAL '1 day'),
        ('status_change', 'Project status updated: Website Redesign', $4, NOW() - INTERVAL '3 hours'),
        ('new_client', 'New client verified: ${clients[4]?.name}', $5, NOW() - INTERVAL '6 hours')
    `, [clients[0]?.id, clients[1]?.id, clients[2]?.id, clients[0]?.id, clients[4]?.id]);

    console.log('✅ 시드 데이터 삽입 완료');
    console.log(`📊 삽입된 데이터:`);
    console.log(`   - 클라이언트: ${clients.length}개`);
    console.log(`   - 프로젝트: 5개`);
    console.log(`   - 활동: 5개`);

  } catch (error) {
    console.error('❌ 시드 데이터 삽입 실패:', error.message);
    throw error;
  }
}

// Run if called directly
if (require.main === module) {
  seedSampleData()
    .then(() => {
      console.log('🎉 시드 데이터 삽입 성공!');
      process.exit(0);
    })
    .catch(error => {
      console.error('💥 시드 데이터 삽입 오류:', error);
      process.exit(1);
    });
}

module.exports = { seedSampleData };