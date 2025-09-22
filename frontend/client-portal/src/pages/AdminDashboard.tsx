import React, { useEffect, useState, useRef, useMemo } from 'react';
import { useCognitoAuth } from '../contexts/CognitoAuthContext';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import '../styles/AdminDashboard.css';
import { Dialog, DialogContent, DialogFooter, DialogHeader, DialogTitle, DialogDescription } from '../components/ui/dialog';
import { Card, CardContent } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { X } from 'lucide-react';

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

interface ProjectRequest {
  id: string;
  clientId: string;
  clientName: string;
  clientEmail?: string;
  companyName?: string;
  eventType: string;
  eventName?: string;
  eventDate?: string;
  requiredPeople?: number;
  standbyTime?: string;
  additionalRequests?: string;
  interpretationTypes: string[];
  languages: string[];
  industries: string[];
  priorities: string[];
  experienceLevel?: string;
  dailyWorkHours?: string;
  status: string;
  createdAt: string;
}

const AdminDashboard: React.FC = () => {
  const { user, logout } = useCognitoAuth();
  const navigate = useNavigate();
  const [dashboardData, setDashboardData] = useState<DashboardData | null>(null);
  const [clients, setClients] = useState<Client[]>([]);
  const [projectRequests, setProjectRequests] = useState<ProjectRequest[]>([]);
  const [selectedRequest, setSelectedRequest] = useState<ProjectRequest | null>(null);
  const [isRequestModalOpen, setIsRequestModalOpen] = useState(false);
  const [clientPage, setClientPage] = useState(1);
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
    if (clients.length > 0) {
      const maxPage = Math.max(1, Math.ceil(clients.length / 20));
      if (clientPage > maxPage) {
        setClientPage(maxPage);
      }
    } else {
      setClientPage(1);
    }
  }, [clients]);

  const fetchAllData = async () => {
    try {
      setIsLoading(true);
      
      // Fetch dashboard data, clients, and projects in parallel
      // Authentication token is automatically added by axios interceptors
      // Note: axios baseURL is already '/api', so we don't need to prefix with /api
      const [dashboardResponse, clientsResponse, projectsResponse, projectRequestsResponse] = await Promise.all([
        axios.get('/admin/dashboard'),
        axios.get('/admin/clients'),
        axios.get('/admin/projects'),
        axios.get('/admin/project-requests')
      ]);
      
      if (dashboardResponse.data.success) {
        setDashboardData(dashboardResponse.data.data);
      }
      
      if (clientsResponse.data.success) {
        setClients(clientsResponse.data.data);
        setClientPage(1);
      }
      
      if (projectRequestsResponse.data.success) {
        setProjectRequests(projectRequestsResponse.data.data);
      }
    } catch (err: any) {
      console.error('Failed to fetch data:', err);
      setError('데이터를 불러오는데 실패했습니다.');
    } finally {
      setIsLoading(false);
    }
  };

  const fetchDashboardData = fetchAllData;

  const latestRequestByClient = useMemo(() => {
    const map = new Map<string, ProjectRequest>();
    projectRequests.forEach((request) => {
      const existing = map.get(request.clientId);
      if (!existing) {
        map.set(request.clientId, request);
        return;
      }

      const existingTime = new Date(existing.createdAt).getTime();
      const requestTime = new Date(request.createdAt).getTime();
      if (requestTime > existingTime) {
        map.set(request.clientId, request);
      }
    });
    return map;
  }, [projectRequests]);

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

  const formatTimestamp = (timestamp: string) => {
    return new Date(timestamp).toLocaleString('ko-KR');
  };

  const formatDate = (date?: string) => {
    return date ? new Date(date).toLocaleDateString('ko-KR') : '-';
  };

  const formatArray = (values: string[]) => {
    return values.length > 0 ? values.join(', ') : '-';
  };

  const renderList = (values: string[]) => {
    if (!values || values.length === 0) {
      return <span className="value">-</span>;
    }

    return (
      <ul className="value-list">
        {values.map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ul>
    );
  };

  const openRequestModal = (request: ProjectRequest) => {
    setSelectedRequest(request);
    setIsRequestModalOpen(true);
  };

  const closeRequestModal = () => {
    setIsRequestModalOpen(false);
    setSelectedRequest(null);
  };

  const clientsPerPage = 20;
  const totalClientPages = Math.max(1, Math.ceil(clients.length / clientsPerPage));
  const paginatedClients = clients.slice((clientPage - 1) * clientsPerPage, clientPage * clientsPerPage);
  const handleClientPageChange = (nextPage: number) => {
    if (nextPage >= 1 && nextPage <= totalClientPages) {
      setClientPage(nextPage);
    }
  };

  const formattedProjectIds = useMemo(() => {
    const idMap = new Map<string, string>();
    if (projectRequests.length === 0 || clients.length === 0) {
      return idMap;
    }

    // Sort all requests by date to calculate daily serial numbers
    const sortedRequests = [...projectRequests].sort((a, b) => new Date(a.createdAt).getTime() - new Date(b.createdAt).getTime());

    const dailyCounts = new Map<string, number>();

    sortedRequests.forEach(request => {
      const date = new Date(request.createdAt);
      const yyyymmdd = `${date.getFullYear()}${(date.getMonth() + 1).toString().padStart(2, '0')}${date.getDate().toString().padStart(2, '0')}`;
      
      const currentCount = dailyCounts.get(yyyymmdd) || 0;
      const serialNumber = (currentCount + 1).toString().padStart(2, '0');
      dailyCounts.set(yyyymmdd, currentCount + 1);

      const client = clients.find(c => c.id === request.clientId);
      // 요구사항: 고객사코드는 관리자가 수동 입력/수정. 초기 표시는 회사명 앞 3글자 또는 N/A로.
      const companyCode = (client?.companyName?.substring(0, 3) || 'N/A').toUpperCase();
      
      const formattedId = `${yyyymmdd}-${serialNumber}-${companyCode}`;
      idMap.set(request.id, formattedId);
    });

    return idMap;
  }, [projectRequests, clients]);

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
          <h2>요약</h2>
          <div className="stats-grid summary-grid">
            <div className="stat-card clients-card">
              <div className="stat-icon clients">👥</div>
              <div className="stat-content">
                <h3>전체 클라이언트</h3>
                <p className="stat-value">{dashboardData?.statistics.totalClients || 0}</p>
              </div>
            </div>
            <div className="stat-card activities-card">
              <div className="stat-content">
                <h3>최근 활동</h3>
                <ul className="activities-inline-list">
                  {(dashboardData?.recentActivities || []).slice(0, 5).map((activity) => (
                    <li key={activity.id}>
                      <span className="activity-desc">{activity.description}</span>
                      <span className="activity-time-inline">{formatTimestamp(activity.timestamp)}</span>
                    </li>
                  ))}
                  {(dashboardData?.recentActivities?.length || 0) === 0 && (
                    <li className="activity-empty">최근 활동이 없습니다.</li>
                  )}
                </ul>
              </div>
            </div>
          </div>
        </section>

        {/* Clients List */}
        <section className="clients-section">
          <h2>의뢰인 목록</h2>
          <div className="table-container">
            <table className="data-table">
              <thead>
                <tr>
                  <th>프로젝트 ID</th>
                  <th>이름</th>
                  <th>전화번호</th>
                  <th>이메일</th>
                  <th>회사명</th>
                  <th>직책</th>
                  <th>등록일</th>
                  <th>요청 내용</th>
                </tr>
              </thead>
              <tbody>
                {paginatedClients.map((client) => {
                  const latestRequest = latestRequestByClient.get(client.id);
                  const projectId = latestRequest ? formattedProjectIds.get(latestRequest.id) : undefined;

                  return (
                    <tr key={client.id}>
                      <td>{projectId || '-'}</td>
                      <td>{client.name}</td>
                      <td>{client.phone}</td>
                      <td>{client.email || '-'}</td>
                      <td>{client.companyName || '-'}</td>
                      <td>{client.jobTitle || '-'}</td>
                      <td>{new Date(client.registeredAt).toLocaleDateString('ko-KR')}</td>
                      <td>
                        {latestRequest ? (
                          <button
                            type="button"
                            className="request-link"
                            onClick={() => {
                              if (latestRequest) {
                                openRequestModal(latestRequest);
                              }
                            }}
                          >
                            요청 보기
                          </button>
                        ) : (
                          <span className="request-link disabled">요청 없음</span>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
            {clients.length === 0 && (
              <div className="no-data">등록된 의뢰인이 없습니다.</div>
            )}
            {clients.length > 0 && (
              <div className="table-footer pagination">
                <button
                  type="button"
                  className="pagination-button"
                  onClick={() => handleClientPageChange(clientPage - 1)}
                  disabled={clientPage === 1}
                >
                  이전
                </button>
                <span className="pagination-info">
                  {clientPage} / {totalClientPages}
                </span>
                <button
                  type="button"
                  className="pagination-button"
                  onClick={() => handleClientPageChange(clientPage + 1)}
                  disabled={clientPage === totalClientPages}
                >
                  다음
                </button>
              </div>
            )}
          </div>
        </section>

        {/* Admin sections trimmed per requirements */}
      </main>

      <Dialog open={isRequestModalOpen && !!selectedRequest} onOpenChange={(open) => { if (!open) closeRequestModal(); }}>
        {selectedRequest && (
          <DialogContent className="p-0">
            <Card className="border-none shadow-none">
              <DialogHeader className="p-8 pb-5">
                <div className="flex items-start justify-between gap-6">
                  <DialogTitle className="text-2xl font-semibold tracking-tight">
                    프로젝트 요청 상세
                  </DialogTitle>
                  <Button
                    variant="ghost"
                    size="icon"
                    className="rounded-full"
                    onClick={closeRequestModal}
                  >
                    <X className="h-5 w-5" />
                    <span className="sr-only">닫기</span>
                  </Button>
                </div>
              </DialogHeader>
              <CardContent className="px-8 pb-6">
                <div className="modal-body">
                  <div className="modal-column">
                    <div className="modal-row">
                      <span className="label">의뢰인</span>
                      <span className="value">{selectedRequest.clientName || '익명'}</span>
                    </div>
                    <div className="modal-row">
                      <span className="label">행사명</span>
                      <span className="value">{selectedRequest.eventName || '-'}</span>
                    </div>
                    <div className="modal-row">
                      <span className="label">행사 날짜</span>
                      <span className="value">{formatDate(selectedRequest.eventDate)}</span>
                    </div>
                    <div className="modal-row">
                      <span className="label">대기 시간</span>
                      <span className="value">{selectedRequest.standbyTime || '-'}</span>
                    </div>
                    <div className="modal-row">
                      <span className="label">근무 시간</span>
                      <span className="value">{selectedRequest.dailyWorkHours || '-'}</span>
                    </div>
                    <div className="modal-row">
                      <span className="label">필요 인원</span>
                      <span className="value">{selectedRequest.requiredPeople ?? '-'}</span>
                    </div>
                    <div className="modal-row">
                      <span className="label">경력</span>
                      <span className="value">{selectedRequest.experienceLevel || '-'}</span>
                    </div>
                    <div className="modal-row">
                      <span className="label">우선순위</span>
                      {renderList(selectedRequest.priorities)}
                    </div>
                  </div>
                  <div className="modal-column">
                    <div className="modal-row">
                      <span className="label">이메일</span>
                      <span className="value">{selectedRequest.clientEmail || '-'}</span>
                    </div>
                    <div className="modal-row">
                      <span className="label">행사 종류</span>
                      <span className="value">{selectedRequest.eventType}</span>
                    </div>
                    <div className="modal-row">
                      <span className="label">언어</span>
                      {renderList(selectedRequest.languages)}
                    </div>
                    <div className="modal-row">
                      <span className="label">통역 종류</span>
                      {renderList(selectedRequest.interpretationTypes)}
                    </div>
                    <div className="modal-row">
                      <span className="label">산업 분야</span>
                      {renderList(selectedRequest.industries)}
                    </div>
                    <div className="modal-row textarea">
                      <span className="label">추가 요청 사항</span>
                      <span className="value">{selectedRequest.additionalRequests || '-'}</span>
                    </div>
                    <div className="modal-row">
                      <span className="label">등록일</span>
                      <span className="value">{formatTimestamp(selectedRequest.createdAt)}</span>
                    </div>
                  </div>
                </div>
              </CardContent>
              <DialogFooter>
                <Button
                  variant="outline"
                  onClick={closeRequestModal}
                  className="px-[calc(theme('spacing.6')+2px)]"
                >
                  닫기
                </Button>
              </DialogFooter>
            </Card>
          </DialogContent>
        )}
      </Dialog>
    </div>
  );
};

export default AdminDashboard;
