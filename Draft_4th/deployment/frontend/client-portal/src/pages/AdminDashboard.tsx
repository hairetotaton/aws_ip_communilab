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
  clientCode?: string; // 고객사 코드 필드 추가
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

  // 고객사 코드 편집 상태 관리
  const [editingClientId, setEditingClientId] = useState<string | null>(null);
  const [editingClientCode, setEditingClientCode] = useState('');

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
      const [dashboardResponse, clientsResponse, projectsResponse, projectRequestsResponse] = await Promise.all([
        axios.get('/admin/dashboard'),
        axios.get('/admin/clients'),
        axios.get('/admin/projects'),
        axios.get('/admin/project-requests')
      ]);
      
      if (dashboardResponse.data.success) setDashboardData(dashboardResponse.data.data);
      if (clientsResponse.data.success) setClients(clientsResponse.data.data);
      if (projectRequestsResponse.data.success) setProjectRequests(projectRequestsResponse.data.data);

    } catch (err: any) {
      console.error('Failed to fetch data:', err);
      setError('데이터를 불러오는데 실패했습니다.');
    } finally {
      setIsLoading(false);
    }
  };

  const latestRequestByClient = useMemo(() => {
    const map = new Map<string, ProjectRequest>();
    projectRequests.forEach((request) => {
      const existing = map.get(request.clientId);
      if (!existing || new Date(request.createdAt).getTime() > new Date(existing.createdAt).getTime()) {
        map.set(request.clientId, request);
      }
    });
    return map;
  }, [projectRequests]);

  const formattedProjectIds = useMemo(() => {
    const idMap = new Map<string, string>();
    if (projectRequests.length === 0) return idMap;

    const sortedRequests = [...projectRequests].sort((a, b) => new Date(a.createdAt).getTime() - new Date(b.createdAt).getTime());
    const dailyCounts = new Map<string, number>();

    sortedRequests.forEach(request => {
      const date = new Date(request.createdAt);
      const yyyymmdd = `${date.getFullYear()}${(date.getMonth() + 1).toString().padStart(2, '0')}${date.getDate().toString().padStart(2, '0')}`;
      
      const currentCount = dailyCounts.get(yyyymmdd) || 0;
      const serialNumber = (currentCount + 1).toString().padStart(2, '0');
      dailyCounts.set(yyyymmdd, currentCount + 1);

      const client = clients.find(c => c.id === request.clientId);
      const companyCode = client?.clientCode || (client?.companyName?.substring(0, 3) || 'N/A').toUpperCase();
      
      const formattedId = `${yyyymmdd}-${serialNumber}-${companyCode}`;
      idMap.set(request.id, formattedId);
    });

    return idMap;
  }, [projectRequests, clients]);

  const handleEditCode = (client: Client, fallbackCode = '') => {
    setEditingClientId(client.id);
    setEditingClientCode((client.clientCode || fallbackCode).toUpperCase());
  };

  const handleCancelEdit = () => {
    setEditingClientId(null);
    setEditingClientCode('');
  };

  const handleSaveCode = async (clientId: string) => {
    if (!/^[A-Z]{2,6}$/.test(editingClientCode)) {
      alert('고객사 코드는 2~6자의 영어 대문자만 사용할 수 있습니다.');
      return;
    }

    try {
      const response = await axios.patch(`/admin/clients/${clientId}/code`, { clientCode: editingClientCode });
      if (response.data.success) {
        setClients(clients.map(c => c.id === clientId ? { ...c, clientCode: editingClientCode, updatedAt: response.data.data.updatedAt } : c));
        handleCancelEdit();
        alert('고객사 코드가 성공적으로 업데이트되었습니다.');
      }
    } catch (err: any) {
      console.error('Failed to update client code:', err);
      const message = err.response?.data?.message || '서버 오류로 인해 업데이트에 실패했습니다.';
      alert(message);
    }
  };

  const handleLogout = async () => {
    try {
      await logout();
      navigate('/admin/login');
    } catch (error) {
      console.error('Logout error:', error);
      navigate('/admin/login');
    }
  };

  const formatTimestamp = (timestamp: string) => new Date(timestamp).toLocaleString('ko-KR');
  const formatDate = (date?: string) => date ? new Date(date).toLocaleDateString('ko-KR') : '-';

  const renderList = (values: string[]) => {
    if (!values || values.length === 0) return <span className="value">-</span>;
    return <ul className="value-list">{values.map((item) => <li key={item}>{item}</li>)}</ul>;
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
    if (nextPage >= 1 && nextPage <= totalClientPages) setClientPage(nextPage);
  };

  if (isLoading) {
    return <div className="dashboard-loading"><div className="spinner"></div><p>대시보드 로딩 중...</p></div>;
  }

  if (error) {
    return <div className="dashboard-error"><h2>오류 발생</h2><p>{error}</p><button onClick={fetchAllData}>다시 시도</button></div>;
  }

  return (
    <div className="admin-dashboard">
      <header className="dashboard-header">
        <div className="header-left">
          <h1>CommuniLab 관리자 대시보드</h1>
          <p>환영합니다, {user?.username}님</p>
        </div>
        <div className="header-right"><button className="logout-button"onClick={handleLogout}>로그아웃</button></div>
      </header>

      <main className="dashboard-main">
        <section className="statistics-section">
          <h2>요약</h2>
          <div className="stats-grid summary-grid">
            <div className="stat-card clients-card"><div className="stat-icon clients"><svg xmlns="http://www.w3.org/2000/svg" width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="#3b5bdb" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg></div><div className="stat-content"><h3>전체 클라이언트</h3><p className="stat-value">{dashboardData?.statistics.totalClients || 0}</p></div></div>
            <div className="stat-card activities-card"><div className="stat-content"><h3>최근 활동</h3><ul className="activities-inline-list">{(dashboardData?.recentActivities || []).slice(0, 5).map((activity) => (<li key={activity.id}><span className="activity-desc">{activity.description}</span><span className="activity-time-inline">{formatTimestamp(activity.timestamp)}</span></li>))}{(dashboardData?.recentActivities?.length || 0) === 0 && (<li className="activity-empty">최근 활동이 없습니다.</li>)}</ul></div></div>
          </div>
        </section>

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
                  const isEditing = editingClientId === client.id;
                  const projectIdParts = projectId ? projectId.split('-') : [];
                  const prefix = projectIdParts.length > 1 ? projectIdParts.slice(0, -1).join('-') : projectId || '';
                  const fallbackProjectCode = projectIdParts.length > 1 ? projectIdParts[projectIdParts.length - 1] : '';
                  const displayCode = client.clientCode || fallbackProjectCode;

                  return (
                    <tr key={client.id}>
                      <td className="project-id-cell">
                        <div className={`project-id-row ${isEditing ? 'editing': ''}`}>
                          <div className="project-id-prefix-group">
                            {prefix && <span className="project-id-prefix">{prefix}</span>}
                            {prefix && <span className="project-id-sep">-</span>}
                            {isEditing ? (
                              <input
                                type="text"value={editingClientCode}
                                onChange={(e) => setEditingClientCode(e.target.value.toUpperCase())}
                                className="code-inline-input"maxLength={6}
                                placeholder="CODE"autoFocus
                              />
                            ) : (
                              <span className={`project-id-code ${displayCode ? '': 'empty'}`}>
                                {displayCode || '-'}
                              </span>
                            )}
                          </div>
                          <div className="code-action-group">
                            {isEditing ? (
                              <>
                                <button onClick={() => handleSaveCode(client.id)} className="edit-btn save">저장</button>
                                <button onClick={handleCancelEdit} className="edit-btn cancel">취소</button>
                              </>
                            ) : (
                              <button onClick={() => handleEditCode(client, displayCode)} className="edit-btn">수정</button>
                            )}
                          </div>
                        </div>
                      </td>
                      <td>{client.name}</td>
                      <td>{client.phone}</td>
                      <td>{client.email || '-'}</td>
                      <td>{client.companyName || '-'}</td>
                      <td>{client.jobTitle || '-'}</td>
                      <td>{new Date(client.registeredAt).toLocaleDateString('ko-KR')}</td>
                      <td>
                        {latestRequest ? (
                          <button type="button"className="request-link"onClick={() => { if (latestRequest) openRequestModal(latestRequest); }}>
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
            {clients.length === 0 && <div className="no-data">등록된 의뢰인이 없습니다.</div>}
            {clients.length > 0 && (
              <div className="table-footer pagination">
                <button type="button"className="pagination-button"onClick={() => handleClientPageChange(clientPage - 1)} disabled={clientPage === 1}>이전</button>
                <span className="pagination-info">{clientPage} / {totalClientPages}</span>
                <button type="button"className="pagination-button"onClick={() => handleClientPageChange(clientPage + 1)} disabled={clientPage === totalClientPages}>다음</button>
              </div>
            )}
          </div>
        </section>
      </main>

      {isRequestModalOpen && selectedRequest && (
        <div className="modal-overlay"onClick={closeRequestModal}>
          <div className="modal-content"onClick={(e) => e.stopPropagation()}>
            <header className="modal-header"><h3>프로젝트 요청 상세</h3><button type="button"className="modal-close"onClick={closeRequestModal}>×</button></header>
            <div className="modal-body">
              <div className="modal-column">
                <div className="modal-row"><span className="label">의뢰인</span><span className="value">{selectedRequest.clientName || '익명'}</span></div>
                <div className="modal-row"><span className="label">행사명</span><span className="value">{selectedRequest.eventName || '-'}</span></div>
                <div className="modal-row"><span className="label">행사 날짜</span><span className="value">{formatDate(selectedRequest.eventDate)}</span></div>
                <div className="modal-row"><span className="label">대기 시간</span><span className="value">{selectedRequest.standbyTime || '-'}</span></div>
                <div className="modal-row"><span className="label">근무 시간</span><span className="value">{selectedRequest.dailyWorkHours || '-'}</span></div>
                <div className="modal-row"><span className="label">필요 인원</span><span className="value">{selectedRequest.requiredPeople ?? '-'}</span></div>
                <div className="modal-row"><span className="label">경력</span><span className="value">{selectedRequest.experienceLevel || '-'}</span></div>
                <div className="modal-row"><span className="label">우선순위</span>{renderList(selectedRequest.priorities)}</div>
              </div>
              <div className="modal-column">
                <div className="modal-row"><span className="label">이메일</span><span className="value">{selectedRequest.clientEmail || '-'}</span></div>
                <div className="modal-row"><span className="label">행사 종류</span><span className="value">{selectedRequest.eventType}</span></div>
                <div className="modal-row"><span className="label">언어</span>{renderList(selectedRequest.languages)}</div>
                <div className="modal-row"><span className="label">통역 종류</span>{renderList(selectedRequest.interpretationTypes)}</div>
                <div className="modal-row"><span className="label">산업 분야</span>{renderList(selectedRequest.industries)}</div>
                <div className="modal-row textarea"><span className="label">추가 요청 사항</span><span className="value">{selectedRequest.additionalRequests || '-'}</span></div>
                <div className="modal-row"><span className="label">등록일</span><span className="value">{formatTimestamp(selectedRequest.createdAt)}</span></div>
              </div>
            </div>
            <footer className="modal-footer"><button type="button"className="modal-close-button"onClick={closeRequestModal}>닫기</button></footer>
          </div>
        </div>
      )}
    </div>
  );
};

export default AdminDashboard;
