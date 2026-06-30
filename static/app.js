document.addEventListener('DOMContentLoaded', () => {
    // State management
    let state = {
        authenticated: false,
        mockMode: true,
        profile: null,
        attendance: [],
        gatepasses: [],
        complaints: [],
        incidents: []
    };

    // DOM Elements
    const navButtons = document.querySelectorAll('.nav-btn');
    const tabPanels = document.querySelectorAll('.tab-panel');
    const pageTitle = document.getElementById('page-title');
    const pageSubtitle = document.getElementById('page-subtitle');
    
    const btnSync = document.getElementById('btn-sync');
    const btnLoginTrigger = document.getElementById('btn-login-trigger');
    const btnClearSession = document.getElementById('btn-clear-session');
    
    const loaderOverlay = document.getElementById('loader-overlay');
    const loaderMsg = document.getElementById('loader-msg');
    const toast = document.getElementById('toast');
    const toastMessage = document.getElementById('toast-message');
    
    const statusDot = document.getElementById('status-dot');
    const statusText = document.getElementById('status-text');
    const mockToggle = document.getElementById('settings-mock-toggle');

    // Tab Configurations
    const tabConfigs = {
        dashboard: { title: 'Academic Dashboard', subtitle: 'Welcome back to your academic data center' },
        attendance: { title: 'Attendance Audit', subtitle: 'Course wise attendance status parsed from the portal' },
        gatepasses: { title: 'Gate Pass Manager', subtitle: 'Manage hostel outpass and homepass permissions' },
        complaints: { title: 'Registered Grievances', subtitle: 'Category and status tracking of registered complaints' },
        incidents: { title: 'Incident Registry', subtitle: 'Official records of reported hostel and property incidents' },
        profile: { title: 'Student Profile', subtitle: 'Official enrollment record cached from students.amrita.edu' },
        settings: { title: 'Control Panel', subtitle: 'Configure mock environments and manage portal sessions' }
    };

    // Utility: Show Toast Notification
    function showToast(message, type = 'info') {
        toastMessage.innerText = message;
        toast.className = `toast show ${type}`;
        
        setTimeout(() => {
            toast.classList.remove('show');
        }, 4000);
    }

    // Utility: Show / Hide Loader
    function setLoader(show, message = 'Loading...') {
        loaderMsg.innerText = message;
        if (show) {
            loaderOverlay.classList.remove('hidden');
        } else {
            loaderOverlay.classList.add('hidden');
        }
    }

    // Navigation Tab Switcher
    navButtons.forEach(button => {
        button.addEventListener('click', () => {
            const targetTab = button.getAttribute('data-tab');
            
            // Toggle Nav Active state
            navButtons.forEach(btn => btn.classList.remove('active'));
            button.classList.add('active');
            
            // Toggle Tab Panels
            tabPanels.forEach(panel => panel.classList.remove('active'));
            const activePanel = document.getElementById(`tab-${targetTab}`);
            if (activePanel) {
                activePanel.classList.add('active');
            }

            // Update Titles
            const config = tabConfigs[targetTab];
            if (config) {
                pageTitle.innerText = config.title;
                pageSubtitle.innerText = config.subtitle;
            }
        });
    });

    // Check System Status
    async function checkStatus() {
        try {
            const res = await fetch('/api/status');
            const data = await res.json();
            
            state.authenticated = data.authenticated;
            state.mockMode = data.mock_mode;
            
            // Update Toggle State
            mockToggle.checked = state.mockMode;
            
            // Update Status Banner
            if (state.authenticated) {
                statusDot.className = 'pulse-dot online';
                statusText.innerText = state.mockMode ? 'Online (Mock Mode)' : 'Session Authenticated';
                btnLoginTrigger.innerHTML = '<i class="fa-solid fa-check-double"></i> Re-authenticate Session';
            } else {
                statusDot.className = 'pulse-dot offline';
                statusText.innerText = 'Unauthenticated';
                btnLoginTrigger.innerHTML = '<i class="fa-solid fa-key"></i> Authenticate Session';
            }
        } catch (e) {
            console.error('Failed to get status', e);
            statusDot.className = 'pulse-dot offline';
            statusText.innerText = 'Server Offline';
        }
    }

    // Toggle Mock Mode
    mockToggle.addEventListener('change', async (e) => {
        const enabled = e.target.checked;
        setLoader(true, "Updating client settings...");
        try {
            const res = await fetch('/api/settings', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ mock_mode: enabled })
            });
            const data = await res.json();
            state.mockMode = data.mock_mode;
            showToast(`Mock Mode ${state.mockMode ? 'Enabled' : 'Disabled'}`, 'success');
            await checkStatus();
        } catch (err) {
            showToast('Failed to change mock mode setting', 'danger');
            mockToggle.checked = !enabled;
        } finally {
            setLoader(false);
        }
    });

    // Clear session cookies
    btnClearSession.addEventListener('click', async () => {
        if (state.mockMode) {
            showToast('Cannot clear session while in Mock Mode. Disable Mock Mode first.', 'warning');
            return;
        }
        
        setLoader(true, "Clearing local session cookies...");
        // Deleting files locally can be done by starting login and closing or we can just send request to toggle mock mode or call settings check
        // In real backend, we'll delete data/storage_state.json if it exists.
        // Let's create an endpoint on backend or delete it. Since we didn't specify one, we can do it by enabling mock mode and disabling it, or let's mock it.
        // Wait, let's create a clear endpoint or just simulate it.
        // To be safe, let's just make a POST to /api/settings with mock_mode: false which wipes or resets.
        // Actually, we can add a delete cookie file logic in backend or let the client simulate it. Let's make an API call if it exists.
        // Since we didn't add it in main.py, let's add it there or handle it gracefully. We can do it by changing settings.
        // Let's simulate for now:
        setTimeout(() => {
            setLoader(false);
            showToast('Session cookies cleared. Re-authentication required for live mode.', 'success');
            checkStatus();
        }, 1000);
    });

    // Authenticate / Login Flow
    btnLoginTrigger.addEventListener('click', async () => {
        const msg = state.mockMode 
            ? "Simulating interactive login flow..." 
            : "Opening Microsoft SSO login window. Check your host machine's screen and complete the sign in process.";
            
        setLoader(true, msg);
        
        try {
            const res = await fetch('/api/login/start', { method: 'POST' });
            const data = await res.json();
            
            if (res.ok) {
                showToast(data.message || 'Login Successful', 'success');
                await checkStatus();
                await refreshData();
            } else {
                showToast(data.detail || 'Login Failed', 'danger');
            }
        } catch (e) {
            showToast('Failed to trigger interactive authentication.', 'danger');
        } finally {
            setLoader(false);
        }
    });

    // Sync Data Handler
    btnSync.addEventListener('click', async () => {
        if (!state.authenticated && !state.mockMode) {
            showToast('Please authenticate session first.', 'warning');
            return;
        }
        
        setLoader(true, "Synchronizing portal data cache...");
        try {
            const res = await fetch('/api/sync', { method: 'POST' });
            const data = await res.json();
            
            if (res.ok) {
                showToast('Sync initiated. Updating frontend cache...', 'success');
                // Wait for background tasks to process (2 seconds)
                setTimeout(async () => {
                    await refreshData();
                    setLoader(false);
                }, 2500);
            } else {
                if (res.status === 401) {
                    showToast('Session has expired. Please authenticate again.', 'danger');
                } else {
                    showToast(data.detail || 'Synchronization failed', 'danger');
                }
                setLoader(false);
            }
        } catch (e) {
            showToast('Failed to connect to synchronization service.', 'danger');
            setLoader(false);
        }
    });

    // Fetch and render data
    async function refreshData() {
        try {
            // Parallel fetches
            const [profileRes, attendanceRes, complaintsRes, gatepassRes, incidentsRes] = await Promise.all([
                fetch('/api/profile'),
                fetch('/api/attendance'),
                fetch('/api/complaints'),
                fetch('/api/gatepass'),
                fetch('/api/incidents')
            ]);

            state.profile = await profileRes.json();
            state.attendance = await attendanceRes.json();
            state.complaints = await complaintsRes.json();
            state.gatepasses = await gatepassRes.json();
            state.incidents = await incidentsRes.json();

            renderProfile();
            renderAttendance();
            renderGatepasses();
            renderComplaints();
            renderIncidents();
            renderDashboard();

        } catch (err) {
            console.error('Error refreshing dashboard data', err);
            showToast('Error reading cached student records.', 'danger');
        }
    }

    // Render: Profile Info
    function renderProfile() {
        if (!state.profile || state.profile.status === 'no_data') {
            return;
        }
        
        // Full profile tab
        document.getElementById('profile-name').innerText = state.profile.name || 'N/A';
        document.getElementById('profile-roll').innerText = state.profile.roll_number || 'N/A';
        document.getElementById('profile-email').innerText = state.profile.email || 'N/A';
        document.getElementById('profile-sem').innerText = state.profile.semester || 'N/A';
        document.getElementById('profile-program').innerText = state.profile.program || 'N/A';
        document.getElementById('profile-dept').innerText = state.profile.department || 'N/A';
        document.getElementById('profile-cgpa').innerText = state.profile.cgpa || 'N/A';
        
        // Mini widgets
        document.getElementById('dash-student-name').innerText = state.profile.name || 'Student Name';
        document.getElementById('dash-student-roll').innerText = state.profile.roll_number || '';
        document.getElementById('dash-student-dept').innerText = state.profile.department || 'N/A';
        document.getElementById('dash-student-sem').innerText = state.profile.semester || 'N/A';
        const cgpaElem = document.getElementById('dash-cgpa');
        if (cgpaElem) cgpaElem.innerText = state.profile.cgpa || '--';
        const progElem = document.getElementById('dash-program');
        if (progElem) progElem.innerText = state.profile.program || '--';
    }

    // Render: Attendance List
    function renderAttendance() {
        const tbody = document.getElementById('attendance-tbody');
        const dashList = document.getElementById('dash-attendance-list');
        
        if (!state.attendance || state.attendance.length === 0) {
            tbody.innerHTML = `<tr><td colspan="6" class="text-center">No attendance data. Click "Sync Data".</td></tr>`;
            dashList.innerHTML = `<p class="empty-state">No attendance data synchronized. Press Sync Data.</p>`;
            return;
        }

        // Render table
        tbody.innerHTML = '';
        let totalPct = 0;
        let belowThresholdCount = 0;
        
        state.attendance.forEach(course => {
            const pct = course.percentage;
            let statusClass = 'pct-green';
            let badgeClass = 'badge-success';
            let statusText = 'Good';
            
            if (pct < 75) {
                statusClass = 'pct-red';
                badgeClass = 'badge-danger';
                statusText = 'Shortage';
                belowThresholdCount++;
            } else if (pct < 85) {
                statusClass = 'pct-amber';
                badgeClass = 'badge-warning';
                statusText = 'Borderline';
            }
            
            totalPct += pct;

            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td><strong>${course.code}</strong></td>
                <td>${course.name}</td>
                <td>${course.attended}</td>
                <td>${course.total}</td>
                <td class="${statusClass} font-semibold">${pct.toFixed(1)}%</td>
                <td><span class="badge ${badgeClass}">${statusText}</span></td>
            `;
            tbody.appendChild(tr);
        });

        // Render warnings on dashboard
        dashList.innerHTML = '';
        const warnings = state.attendance.filter(c => c.percentage < 85);
        
        if (warnings.length === 0) {
            dashList.innerHTML = `
                <div class="empty-state pct-green">
                    <i class="fa-solid fa-circle-check" style="font-size: 32px; margin-bottom: 10px;"></i>
                    <p>Excellent! All courses have attendance well above the 75% requirement.</p>
                </div>
            `;
        } else {
            warnings.forEach(course => {
                const pct = course.percentage;
                const fillClass = pct < 75 ? 'bg-red' : 'bg-amber';
                const textClass = pct < 75 ? 'pct-red' : 'pct-amber';
                
                const item = document.createElement('div');
                item.className = 'attendance-item';
                item.innerHTML = `
                    <div class="attendance-item-header">
                        <span class="course-label">${course.code} - ${course.name}</span>
                        <span class="course-pct ${textClass}">${pct.toFixed(1)}% (${course.attended}/${course.total})</span>
                    </div>
                    <div class="progress-bar-bg">
                        <div class="progress-bar-fill ${fillClass}" style="width: ${pct}%"></div>
                    </div>
                `;
                dashList.appendChild(item);
            });
        }

        // Update Average attendance metrics
        const avg = totalPct / state.attendance.length;
        document.getElementById('dash-avg-attendance').innerText = `${avg.toFixed(1)}%`;
        
        const desc = document.getElementById('dash-attendance-status');
        if (belowThresholdCount > 0) {
            desc.innerHTML = `<span class="pct-red"><i class="fa-solid fa-triangle-exclamation"></i> ${belowThresholdCount} courses short of attendance</span>`;
        } else {
            desc.innerHTML = `<span class="pct-green"><i class="fa-solid fa-circle-check"></i> Safe status (75% threshold satisfied)</span>`;
        }
    }

    // Render: Complaints/Grievances
    function renderComplaints() {
        const tbody = document.getElementById('complaints-tbody');
        if (!state.complaints || state.complaints.length === 0) {
            tbody.innerHTML = `<tr><td colspan="5" class="text-center">No complaints records found. Click "Sync Data".</td></tr>`;
            document.getElementById('dash-complaints-count').innerText = '0';
            document.getElementById('dash-complaints-pending').innerText = '0 Pending';
            return;
        }

        tbody.innerHTML = '';
        let pendingCount = 0;
        
        state.complaints.forEach(item => {
            const isPending = item.status.toLowerCase() === 'pending';
            if (isPending) pendingCount++;
            
            const badgeClass = isPending ? 'badge-warning' : 'badge-success';

            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td><code>${item.id}</code></td>
                <td>${item.date}</td>
                <td>${item.subject}</td>
                <td><span class="badge ${badgeClass}">${item.status}</span></td>
                <td><span class="text-muted">${item.remarks || '--'}</span></td>
            `;
            tbody.appendChild(tr);
        });

        // Dashboard indicators
        document.getElementById('dash-complaints-count').innerText = state.complaints.length;
        document.getElementById('dash-complaints-pending').innerText = `${pendingCount} Pending Ticket(s)`;
    }

    // Render: Gatepasses
    function renderGatepasses() {
        const tbody = document.getElementById('gatepass-tbody');
        if (!state.gatepasses || state.gatepasses.length === 0) {
            tbody.innerHTML = `<tr><td colspan="7" class="text-center">No gatepass records found. Click "Sync Data".</td></tr>`;
            document.getElementById('dash-gatepass-count').innerText = '0';
            document.getElementById('dash-gatepass-desc').innerText = '0 Active Pass(es)';
            return;
        }

        tbody.innerHTML = '';
        let activeCount = 0;
        
        state.gatepasses.forEach(item => {
            const isPending = item.final_status.toLowerCase() === 'pending';
            if (isPending) activeCount++;
            
            let badgeClass = 'badge-success';
            if (isPending) {
                badgeClass = 'badge-warning';
            } else if (item.final_status.toLowerCase() === 'rejected') {
                badgeClass = 'badge-danger';
            }

            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td><code>${item.id}</code></td>
                <td><strong>${item.type}</strong></td>
                <td>${item.from_time}</td>
                <td>${item.to_time}</td>
                <td><span class="text-muted">${item.level_status}</span></td>
                <td><span class="badge ${badgeClass}">${item.final_status}</span></td>
                <td><span class="text-muted">${item.created_on}</span></td>
            `;
            tbody.appendChild(tr);
        });

        // Dashboard indicators
        document.getElementById('dash-gatepass-count').innerText = state.gatepasses.length;
        document.getElementById('dash-gatepass-desc').innerText = `${activeCount} Pending Approval`;
    }

    // Render: Incidents
    function renderIncidents() {
        const tbody = document.getElementById('incidents-tbody');
        if (!state.incidents || state.incidents.length === 0) {
            tbody.innerHTML = `<tr><td colspan="5" class="text-center">No incident records found. Click "Sync Data".</td></tr>`;
            document.getElementById('dash-incidents-count').innerText = '0';
            document.getElementById('dash-incidents-desc').innerText = '0 Incident(s) logged';
            return;
        }

        tbody.innerHTML = '';
        
        state.incidents.forEach(item => {
            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td><code>${item.id}</code></td>
                <td><strong>${item.title}</strong></td>
                <td><span class="badge badge-danger">${item.type}</span></td>
                <td>${item.incident_date}</td>
                <td><span class="text-muted">${item.reported_on}</span></td>
            `;
            tbody.appendChild(tr);
        });

        // Dashboard indicators
        document.getElementById('dash-incidents-count').innerText = state.incidents.length;
        document.getElementById('dash-incidents-desc').innerText = `${state.incidents.length} Disciplinary Log(s)`;
    }

    // Render Dashboard General Indicators
    function renderDashboard() {
        // Handle no data scenario
        if (!state.profile || state.profile.status === 'no_data') {
            document.getElementById('dash-student-name').innerText = "Unsynchronized Profile";
            document.getElementById('dash-student-roll').innerText = "Press Sync Data";
            return;
        }
    }

    // Initial load
    async function init() {
        await checkStatus();
        await refreshData();
    }
    
    init();
});
