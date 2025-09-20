import React, { useEffect, useState, useRef } from 'react';
import { useCognitoAuth } from '../contexts/CognitoAuthContext';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import '../styles/AdminDashboard.css';

interface DashboardData {
  statistics: {
    totalClients: number;
    activeProjects: number;
    completedProjects: number;
    pendingRequests: number;
  };
  recentActivities: Array<{
    id: number;
    type: string;
    description: string;
    timestamp: string;
  }>;
  systemHealth: {
    status: string;
    uptime: number;
    timestamp: string;
  };
}

interface Client {
  id: string;
  name: string;
  phone: string;
  email: string;
  companyName?: string;
  jobTitle?: string;
  status: string;
  registeredAt: string;
  updatedAt: string;
}

interface Project {
  id: number;
  clientName: string;
  projectName: string;
  status: string;
  startDate: string;
  deadline: string;
  progress: number;
}

const AdminDashboard: React.FC = () => {
  const { user, logout } = useCognitoAuth();
  const navigate = useNavigate();
  const [dashboardData, setDashboardData] = useState<DashboardData | null>(null);
  const [clients, setClients] = useState<Client[]>([]);
  const [projects, setProjects] = useState<Project[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const previousClientCountRef = useRef<number | null>(null);

  useEffect(() => {
    fetchAllData();
  }, []);

  useEffect(() => {
    if (
      previousClientCountRef.current !== null &&
      clients.length > previousClientCountRef.current
    ) {
      const diff = clients.length - previousClientCountRef.current;
      window.alert(`새 의뢰인 ${diff}명 등록되었습니다.`);
    }
    previousClientCountRef.current = clients.length;
  }, [clients]);

  const fetchAllData = async () => {
    try {
      setIsLoading(true);
      
      // Fetch dashboard data, clients, and projects in parallel
      // Authentication token is automatically added by axios interceptors
      // Note: axios baseURL is already '/api', so we don't need to prefix with /api
      const [dashboardResponse, clientsResponse, projectsResponse] = await Promise.all([
        axios.get('/admin/dashboard'),
        axios.get('/admin/clients'),
        axios.get('/admin/projects')
      ]);
      
      if (dashboardResponse.data.success) {
        setDashboardData(dashboardResponse.data.data);
      }
      
      if (clientsResponse.data.success) {
        setClients(clientsResponse.data.data);
      }
      
      if (projectsResponse.data.success) {
        setProjects(projectsResponse.data.data);
      }
    } catch (err: any) {
      console.error('Failed to fetch data:', err);
      setError('데이터를 불러오는데 실패했습니다.');
    } finally {
      setIsLoading(false);
    }
  };

  const fetchDashboardData = fetchAllData;

  const handleLogout = async () => {
    try {
      await logout();
      navigate('/admin/login');
    } catch (error) {
      console.error('Logout error:', error);
      // Force navigation even if logout fails
      navigate('/admin/login');
    }
  };

  const formatUptime = (seconds: number) => {
    const days = Math.floor(seconds / 86400);
    const hours = Math.floor((seconds % 86400) / 3600);
    const minutes = Math.floor((seconds % 3600) / 60);
    return `${days}일 ${hours}시간 ${minutes}분`;
  };

  const formatTimestamp = (timestamp: string) => {
    return new Date(timestamp).toLocaleString('ko-KR');
  };

  if (isLoading) {
    return (
      <div className="dashboard-loading">
        <div className="spinner"></div>
        <p>대시보드 로딩 중...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="dashboard-error">
        <h2>오류 발생</h2>
        <p>{error}</p>
        <button onClick={fetchDashboardData}>다시 시도</button>
      </div>
    );
  }

  return (
    <div className="admin-dashboard">
      {/* Header */}
      <header className="dashboard-header">
        <div className="header-left">
          <h1>CommuniLab 관리자 대시보드</h1>
          <p>환영합니다, {user?.username}님</p>
        </div>
        <div className="header-right">
          <button className="logout-button" onClick={handleLogout}>
            로그아웃
          </button>
        </div>
      </header>

      {/* Main Content */}
      <main className="dashboard-main">
        {/* Statistics Cards */}
        <section className="statistics-section">
          <h2>통계 요약</h2>
          <div className="stats-grid">
            <div className="stat-card">
              <div className="stat-icon clients">👥</div>
              <div className="stat-content">
                <h3>전체 클라이언트</h3>
                <p className="stat-value">{dashboardData?.statistics.totalClients || 0}</p>
              </div>
            </div>
            <div className="stat-card">
              <div className="stat-icon active">🚀</div>
              <div className="stat-content">
                <h3>진행 중인 프로젝트</h3>
                <p className="stat-value">{dashboardData?.statistics.activeProjects || 0}</p>
              </div>
            </div>
            <div className="stat-card">
              <div className="stat-icon completed">✅</div>
              <div className="stat-content">
                <h3>완료된 프로젝트</h3>
                <p className="stat-value">{dashboardData?.statistics.completedProjects || 0}</p>
              </div>
            </div>
            <div className="stat-card">
              <div className="stat-icon pending">⏳</div>
              <div className="stat-content">
                <h3>대기 중인 요청</h3>
                <p className="stat-value">{dashboardData?.statistics.pendingRequests || 0}</p>
              </div>
            </div>
          </div>
        </section>

        {/* Recent Activities */}
        <section className="activities-section">
          <h2>최근 활동</h2>
          <div className="activities-list">
            {dashboardData?.recentActivities.map((activity) => (
              <div key={activity.id} className="activity-item">
                <div className="activity-icon">
                  {activity.type === 'new_client' && '👤'}
                  {activity.type === 'project_completed' && '✅'}
                  {activity.type === 'new_request' && '📨'}
                </div>
                <div className="activity-content">
                  <p className="activity-description">{activity.description}</p>
                  <p className="activity-time">{formatTimestamp(activity.timestamp)}</p>
                </div>
              </div>
            ))}
          </div>
        </section>

        {/* System Health */}
        <section className="system-section">
          <h2>시스템 상태</h2>
          <div className="system-info">
            <div className="system-status">
              <span className={`status-indicator ${dashboardData?.systemHealth.status}`}></span>
              <span className="status-text">
                {dashboardData?.systemHealth.status === 'operational' ? '정상 작동 중' : '점검 필요'}
              </span>
            </div>
            <div className="system-uptime">
              <strong>가동 시간:</strong> {formatUptime(dashboardData?.systemHealth.uptime || 0)}
            </div>
            <div className="system-updated">
              <strong>마지막 업데이트:</strong> {formatTimestamp(dashboardData?.systemHealth.timestamp || '')}
            </div>
          </div>
        </section>

        {/* Clients List */}
        <section className="clients-section">
          <h2>의뢰인 목록 (최근 등록)</h2>
          <div className="table-container">
            <table className="data-table">
              <thead>
                <tr>
                  <th>번호</th>
                  <th>이름</th>
                  <th>전화번호</th>
                  <th>이메일</th>
                  <th>회사명</th>
                  <th>직책</th>
                  <th>상태</th>
                  <th>등록일</th>
                </tr>
              </thead>
              <tbody>
                {clients.slice(0, 10).map((client, index) => (
                  <tr key={client.id}>
                    <td>{index + 1}</td>
                    <td>{client.name}</td>
                    <td>{client.phone}</td>
                    <td>{client.email || '-'}</td>
                    <td>{client.companyName || '-'}</td>
                    <td>{client.jobTitle || '-'}</td>
                    <td>
                      <span className={`status-badge ${client.status}`}>
                        {client.status === 'pending' ? '대기중' : 
                         client.status === 'approved' ? '승인됨' : 
                         client.status === 'rejected' ? '거절됨' : client.status}
                      </span>
                    </td>
                    <td>{new Date(client.registeredAt).toLocaleDateString('ko-KR')}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            {clients.length === 0 && (
              <div className="no-data">등록된 의뢰인이 없습니다.</div>
            )}
            {clients.length > 10 && (
              <div className="table-footer">
                전체 {clients.length}명 중 최근 10명 표시
              </div>
            )}
          </div>
        </section>

        {/* Projects List */}
        <section className="projects-section">
          <h2>프로젝트 목록</h2>
          <div className="table-container">
            <table className="data-table">
              <thead>
                <tr>
                  <th>프로젝트명</th>
                  <th>의뢰인</th>
                  <th>상태</th>
                  <th>시작일</th>
                  <th>마감일</th>
                  <th>진행률</th>
                </tr>
              </thead>
              <tbody>
                {projects.slice(0, 10).map(project => (
                  <tr key={project.id}>
                    <td>{project.projectName}</td>
                    <td>{project.clientName}</td>
                    <td>
                      <span className={`status-badge ${project.status}`}>
                        {project.status === 'in_progress' ? '진행중' :
                         project.status === 'completed' ? '완료' :
                         project.status === 'pending' ? '대기중' : project.status}
                      </span>
                    </td>
                    <td>{project.startDate ? new Date(project.startDate).toLocaleDateString('ko-KR') : '-'}</td>
                    <td>{project.deadline ? new Date(project.deadline).toLocaleDateString('ko-KR') : '-'}</td>
                    <td>
                      <div className="progress-bar">
                        <div className="progress-fill" style={{ width: `${project.progress}%` }}>
                          {project.progress}%
                        </div>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            {projects.length === 0 && (
              <div className="no-data">등록된 프로젝트가 없습니다.</div>
            )}
            {projects.length > 10 && (
              <div className="table-footer">
                전체 {projects.length}개 중 최근 10개 표시
              </div>
            )}
          </div>
        </section>

        {/* Quick Actions */}
        <section className="actions-section">
          <h2>빠른 작업</h2>
          <div className="actions-grid">
            <button className="action-button">
              <span className="action-icon">👥</span>
              <span>클라이언트 관리</span>
            </button>
            <button className="action-button">
              <span className="action-icon">📁</span>
              <span>프로젝트 관리</span>
            </button>
            <button className="action-button">
              <span className="action-icon">📊</span>
              <span>보고서 생성</span>
            </button>
            <button className="action-button">
              <span className="action-icon">⚙️</span>
              <span>설정</span>
            </button>
          </div>
        </section>
      </main>
    </div>
  );
};

export default AdminDashboard;
