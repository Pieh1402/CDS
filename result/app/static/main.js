/**
 * Main JavaScript file for university classroom planning app
 */

// Global variables for charts
let currentChart = null;
let forecastStudentChart = null;
let forecastRoomChart = null;
let shiftChart = null;

// Initialize the application
document.addEventListener('DOMContentLoaded', function() {
    initializeApp();
});

function initializeApp() {
    // Set up event listeners
    setupEventListeners();
    
    // Initialize form with current year
    const currentYear = new Date().getFullYear();
    document.getElementById('nam_hoc').value = `${currentYear}-${currentYear + 1}`;
    
    // Initialize department list for dynamic inputs
    loadDepartmentList();
}

function setupEventListeners() {
    // Form submissions
    const calculationForm = document.getElementById('calculationForm');
    const forecastBtn = document.getElementById('forecastBtn');
    const exportBtn = document.getElementById('exportBtn');
    const inputByKhoa = document.getElementById('inputByKhoa');
    const addKhoaBtn = document.getElementById('addKhoa');
    const forecastByKhoa = document.getElementById('forecastByKhoa');
    
    console.log('Setting up event listeners...');
    console.log('Elements found:', {
        calculationForm: !!calculationForm,
        forecastBtn: !!forecastBtn,
        exportBtn: !!exportBtn,
        inputByKhoa: !!inputByKhoa,
        addKhoaBtn: !!addKhoaBtn,
        forecastByKhoa: !!forecastByKhoa
    });
    
    if (calculationForm) {
        calculationForm.addEventListener('submit', handleCalculation);
        console.log('✓ Calculation form listener added');
    }
    
    if (forecastBtn) {
        forecastBtn.addEventListener('click', handleForecast);
        console.log('✓ Forecast button listener added');
    }
    
    if (exportBtn) {
        exportBtn.addEventListener('click', handleExport);
        console.log('✓ Export button listener added');
    }
    
    // Input mode toggle - CRITICAL
    if (inputByKhoa) {
        inputByKhoa.addEventListener('change', toggleInputMode);
        console.log('✓ Input by khoa checkbox listener added');
    } else {
        console.error('❌ inputByKhoa checkbox not found!');
    }
    
    // Forecast by khoa toggle
    if (forecastByKhoa) {
        forecastByKhoa.addEventListener('change', toggleForecastKhoaMode);
        console.log('✓ Forecast by khoa checkbox listener added');
    }
    
    // Add department button
    if (addKhoaBtn) {
        addKhoaBtn.addEventListener('click', addKhoaInput);
        console.log('✓ Add khoa button listener added');
    } else {
        console.error('❌ addKhoa button not found!');
    }
}

function toggleInputMode() {
    const isChecked = document.getElementById('inputByKhoa').checked;
    const totalMode = document.getElementById('totalInputMode');
    const khoaMode = document.getElementById('khoaInputMode');
    
    console.log('Toggle input mode:', isChecked);
    console.log('Total mode element:', totalMode);
    console.log('Khoa mode element:', khoaMode);
    
    if (isChecked) {
        // Hide total mode, show khoa mode
        totalMode.classList.add('hidden');
        khoaMode.classList.remove('hidden');
        console.log('Switched to khoa mode');
        // Add initial department input if none exist
        if (document.getElementById('khoaInputs').children.length === 0) {
            addKhoaInput();
            console.log('Added initial khoa input');
        }
    } else {
        // Show total mode, hide khoa mode
        totalMode.classList.remove('hidden');
        khoaMode.classList.add('hidden');
        console.log('Switched to total mode');
    }
}

function addKhoaInput() {
    const container = document.getElementById('khoaInputs');
    const index = container.children.length;
    
    const khoaDiv = document.createElement('div');
    khoaDiv.className = 'border border-gray-200 rounded-lg p-3 space-y-2';
    khoaDiv.innerHTML = `
        <div class="flex justify-between items-center">
            <input type="text" name="khoa_${index}" placeholder="Mã khoa (VD: CNTT)" 
                   class="flex-1 px-2 py-1 border border-gray-300 rounded text-sm focus:outline-none focus:ring-1 focus:ring-blue-500">
            <button type="button" onclick="removeKhoaInput(this)" class="ml-2 text-red-600 hover:text-red-800 text-sm">Xóa</button>
        </div>
        <div class="grid grid-cols-2 gap-2">
            <input type="number" name="sv_ra_truong_${index}" placeholder="SV ra trường" min="0"
                   class="px-2 py-1 border border-gray-300 rounded text-sm focus:outline-none focus:ring-1 focus:ring-blue-500">
            <input type="number" name="sv_tan_sinh_${index}" placeholder="SV tân sinh" min="0"
                   class="px-2 py-1 border border-gray-300 rounded text-sm focus:outline-none focus:ring-1 focus:ring-blue-500">
        </div>
    `;
    
    container.appendChild(khoaDiv);
}

function removeKhoaInput(button) {
    button.closest('.border').remove();
}

async function loadDepartmentList() {
    try {
        const response = await fetch('/api/departments');
        if (response.ok) {
            const departments = await response.json();
            // Store for later use in auto-complete or suggestions
            window.departmentList = departments;
            
            // Populate forecast khoa selection
            populateForecastKhoaList(departments);
        }
    } catch (error) {
        console.error('Error loading departments:', error);
    }
}

function populateForecastKhoaList(departments) {
    const container = document.getElementById('forecastKhoaList');
    if (!container) return;
    
    container.innerHTML = '';
    
    departments.forEach(dept => {
        const div = document.createElement('div');
        div.className = 'flex items-center';
        div.innerHTML = `
            <input type="checkbox" 
                   id="forecast_khoa_${dept.khoa}" 
                   value="${dept.khoa}" 
                   class="forecast-khoa-checkbox mr-2">
            <label for="forecast_khoa_${dept.khoa}" 
                   class="text-sm text-gray-700 cursor-pointer">
                ${dept.ten_khoa} (${dept.khoa})
            </label>
        `;
        container.appendChild(div);
    });
}

function toggleForecastKhoaMode() {
    const isChecked = document.getElementById('forecastByKhoa').checked;
    const khoaSelection = document.getElementById('forecastKhoaSelection');
    
    console.log('Toggle forecast khoa mode:', isChecked);
    
    if (isChecked) {
        khoaSelection.classList.remove('hidden');
    } else {
        khoaSelection.classList.add('hidden');
    }
}

async function handleCalculation(event) {
    event.preventDefault();
    
    const calculateBtn = document.getElementById('calculateBtn');
    const calculateLoader = document.getElementById('calculateLoader');
    
    // Show loading state
    calculateLoader.classList.remove('hidden');
    calculateBtn.disabled = true;
    
    try {
        const formData = collectFormData();
        
        const response = await fetch('/calc-current', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(formData)
        });
        
        const result = await response.json();
        
        if (response.ok) {
            displayCurrentResults(result);
            loadShiftSummary();
            hideError();
        } else {
            showError(result.error || 'Lỗi không xác định');
        }
        
    } catch (error) {
        showError('Lỗi kết nối: ' + error.message);
    } finally {
        calculateLoader.classList.add('hidden');
        calculateBtn.disabled = false;
    }
}

function collectFormData() {
    const namHoc = document.getElementById('nam_hoc').value;
    const inputByKhoa = document.getElementById('inputByKhoa').checked;
    
    if (inputByKhoa) {
        // Collect department-specific data
        const byKhoa = [];
        const khoaInputs = document.getElementById('khoaInputs');
        
        for (let i = 0; i < khoaInputs.children.length; i++) {
            const khoaDiv = khoaInputs.children[i];
            const khoa = khoaDiv.querySelector(`input[name="khoa_${i}"]`).value;
            const svRaTruong = parseInt(khoaDiv.querySelector(`input[name="sv_ra_truong_${i}"]`).value) || 0;
            const svTanSinh = parseInt(khoaDiv.querySelector(`input[name="sv_tan_sinh_${i}"]`).value) || 0;
            
            if (khoa) {
                byKhoa.push({
                    khoa: khoa,
                    sv_ra_truong: svRaTruong,
                    sv_tan_sinh: svTanSinh
                });
            }
        }
        
        return {
            nam_hoc: namHoc,
            by_khoa: byKhoa
        };
    } else {
        // Collect total data
        const svRaTruong = parseInt(document.getElementById('sv_ra_truong').value) || 0;
        const svTanSinh = parseInt(document.getElementById('sv_tan_sinh').value) || 0;
        
        return {
            nam_hoc: namHoc,
            sv_ra_truong: svRaTruong,
            sv_tan_sinh: svTanSinh
        };
    }
}

function displayCurrentResults(data) {
    // Show results section
    const resultsDiv = document.getElementById('currentResults');
    resultsDiv.classList.remove('hidden');
    
    // Update summary cards
    document.getElementById('result-total-sv').textContent = data.sv_tong.toLocaleString();
    document.getElementById('result-phong-may').textContent = data.phong_may;
    document.getElementById('result-phong-to').textContent = data.phong_to;
    document.getElementById('result-phong-nho').textContent = data.phong_nho;
    document.getElementById('result-tong-phong').textContent = data.tong_phong;
    
    // Update department details table
    updateKhoaDetailsTable(data.by_khoa);
    
    // Update current year chart
    updateCurrentChart(data.by_khoa);
    
    // Scroll to results
    resultsDiv.scrollIntoView({ behavior: 'smooth' });
}

function updateKhoaDetailsTable(khoaData) {
    const tbody = document.getElementById('khoaDetailsTable');
    tbody.innerHTML = '';
    
    khoaData.forEach(khoa => {
        const row = document.createElement('tr');
        row.innerHTML = `
            <td class="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">${khoa.ten_khoa || khoa.khoa}</td>
            <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-900">${khoa.sv.toLocaleString()}</td>
            <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-900">${khoa.phong_may}</td>
            <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-900">${khoa.phong_to}</td>
            <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-900">${khoa.phong_nho}</td>
            <td class="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">${khoa.tong_phong}</td>
            <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                <div class="text-xs">
                    <div class="font-medium text-primary">Ca 1:</div>
                    <div>Máy: ${khoa.ca_hoc.ca1.phong_may}, To: ${khoa.ca_hoc.ca1.phong_to}, Nhỏ: ${khoa.ca_hoc.ca1.phong_nho}</div>
                    <div class="font-medium text-secondary mt-1">Ca 2:</div>
                    <div>Máy: ${khoa.ca_hoc.ca2.phong_may}, To: ${khoa.ca_hoc.ca2.phong_to}, Nhỏ: ${khoa.ca_hoc.ca2.phong_nho}</div>
                </div>
            </td>
        `;
        tbody.appendChild(row);
    });
}

function updateCurrentChart(khoaData) {
    const ctx = document.getElementById('currentChart').getContext('2d');
    
    // Destroy existing chart
    if (currentChart) {
        currentChart.destroy();
    }
    
    const labels = khoaData.map(k => k.ten_khoa || k.khoa);
    const phongMayData = khoaData.map(k => k.phong_may);
    const phongToData = khoaData.map(k => k.phong_to);
    const phongNhoData = khoaData.map(k => k.phong_nho);
    
    currentChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [
                {
                    label: 'Phòng máy',
                    data: phongMayData,
                    backgroundColor: 'rgba(243, 115, 32, 0.8)',
                    borderColor: 'rgba(243, 115, 32, 1)',
                    borderWidth: 1
                },
                {
                    label: 'Phòng to',
                    data: phongToData,
                    backgroundColor: 'rgba(0, 53, 143, 0.8)',
                    borderColor: 'rgba(0, 53, 143, 1)',
                    borderWidth: 1
                },
                {
                    label: 'Phòng nhỏ',
                    data: phongNhoData,
                    backgroundColor: 'rgba(243, 115, 32, 0.6)',
                    borderColor: 'rgba(243, 115, 32, 1)',
                    borderWidth: 1
                }
            ]
        },
        options: {
            responsive: true,
            scales: {
                x: {
                    stacked: true
                },
                y: {
                    stacked: true,
                    beginAtZero: true
                }
            },
            plugins: {
                title: {
                    display: true,
                    text: 'Số phòng học theo khoa'
                },
                legend: {
                    display: true,
                    position: 'top'
                }
            }
        }
    });
}

async function handleForecast() {
    const forecastBtn = document.getElementById('forecastBtn');
    const forecastLoader = document.getElementById('forecastLoader');
    const namHoc = document.getElementById('nam_hoc').value;
    const forecastByKhoa = document.getElementById('forecastByKhoa').checked;
    
    if (!namHoc) {
        showError('Vui lòng nhập năm học hiện tại');
        return;
    }
    
    // Collect selected departments if forecast by khoa is enabled
    let selectedKhoa = null;
    if (forecastByKhoa) {
        const checkboxes = document.querySelectorAll('.forecast-khoa-checkbox:checked');
        selectedKhoa = Array.from(checkboxes).map(cb => cb.value);
        
        if (selectedKhoa.length === 0) {
            showError('Vui lòng chọn ít nhất một khoa để dự báo');
            return;
        }
    }
    
    // Show loading state
    forecastLoader.classList.remove('hidden');
    forecastBtn.disabled = true;
    
    try {
        const requestData = {
            nam_hoc_hien_tai: namHoc
        };
        
        if (selectedKhoa && selectedKhoa.length > 0) {
            requestData.khoa_list = selectedKhoa;
        }
        
        const response = await fetch('/forecast-3y', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(requestData)
        });
        
        const result = await response.json();
        
        if (response.ok) {
            displayForecastResults(result, selectedKhoa);
            hideError();
        } else {
            showError(result.error || 'Lỗi dự báo không xác định');
        }
        
    } catch (error) {
        showError('Lỗi kết nối dự báo: ' + error.message);
    } finally {
        forecastLoader.classList.add('hidden');
        forecastBtn.disabled = false;
    }
}

function displayForecastResults(data, selectedKhoa) {
    // Show forecast results section
    const forecastDiv = document.getElementById('forecastResults');
    forecastDiv.classList.remove('hidden');
    
    // Update title if forecasting specific departments
    const titleElement = forecastDiv.querySelector('h2');
    if (selectedKhoa && selectedKhoa.length > 0) {
        titleElement.textContent = `Kết quả dự báo 3 năm cho ${selectedKhoa.length} khoa`;
    } else {
        titleElement.textContent = 'Kết quả dự báo 3 năm';
    }
    
    // Update forecast charts
    updateForecastCharts(data.scenarios);
    
    // Update forecast table
    updateForecastTable(data.scenarios, selectedKhoa);
    
    // Scroll to results
    forecastDiv.scrollIntoView({ behavior: 'smooth' });
}

function updateForecastCharts(scenarios) {
    // Student forecast chart
    const studentCtx = document.getElementById('forecastStudentChart').getContext('2d');
    
    if (forecastStudentChart) {
        forecastStudentChart.destroy();
    }
    
    // Room forecast chart
    const roomCtx = document.getElementById('forecastRoomChart').getContext('2d');
    
    if (forecastRoomChart) {
        forecastRoomChart.destroy();
    }
    
    // Prepare data
    const labels = [];
    const datasets = {
        students: [],
        rooms: []
    };
    
    const colors = {
        'low': { bg: 'rgba(239, 68, 68, 0.8)', border: 'rgba(239, 68, 68, 1)' },
        'base': { bg: 'rgba(59, 130, 246, 0.8)', border: 'rgba(59, 130, 246, 1)' },
        'high': { bg: 'rgba(34, 197, 94, 0.8)', border: 'rgba(34, 197, 94, 1)' }
    };
    
    // Get labels from first scenario
    const firstScenario = Object.values(scenarios)[0];
    if (firstScenario) {
        labels.push(...firstScenario.map(item => item.nam_hoc));
    }
    
    // Create datasets for each scenario
    Object.entries(scenarios).forEach(([scenario, data]) => {
        const color = colors[scenario] || colors['base'];
        
        datasets.students.push({
            label: scenario.charAt(0).toUpperCase() + scenario.slice(1),
            data: data.map(item => item.sv),
            backgroundColor: color.bg,
            borderColor: color.border,
            borderWidth: 2,
            fill: false
        });
        
        datasets.rooms.push({
            label: scenario.charAt(0).toUpperCase() + scenario.slice(1),
            data: data.map(item => item.tong_phong),
            backgroundColor: color.bg,
            borderColor: color.border,
            borderWidth: 2,
            fill: false
        });
    });
    
    // Create student chart
    forecastStudentChart = new Chart(studentCtx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: datasets.students
        },
        options: {
            responsive: true,
            scales: {
                y: {
                    beginAtZero: false
                }
            },
            plugins: {
                title: {
                    display: true,
                    text: 'Dự báo số sinh viên theo năm'
                },
                legend: {
                    display: true,
                    position: 'top'
                }
            }
        }
    });
    
    // Create room chart
    forecastRoomChart = new Chart(roomCtx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: datasets.rooms
        },
        options: {
            responsive: true,
            scales: {
                y: {
                    beginAtZero: true
                }
            },
            plugins: {
                title: {
                    display: true,
                    text: 'Dự báo số phòng học theo năm'
                },
                legend: {
                    display: true,
                    position: 'top'
                }
            }
        }
    });
}

function updateForecastTable(scenarios, selectedKhoa) {
    const tbody = document.getElementById('forecastTable');
    tbody.innerHTML = '';
    
    // Flatten all scenarios into a single table
    Object.entries(scenarios).forEach(([scenario, data]) => {
        data.forEach(item => {
            const row = document.createElement('tr');
            
            // Add department info if available
            let khoaInfo = '';
            if (item.khoa_list && item.khoa_list.length > 0) {
                khoaInfo = `<div class="text-xs text-gray-500 mt-1">${item.khoa_list.join(', ')}</div>`;
            }
            
            row.innerHTML = `
                <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                    ${item.nam_hoc}
                    ${khoaInfo}
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                    <span class="px-2 py-1 text-xs font-semibold rounded-full 
                          ${scenario === 'low' ? 'bg-red-100 text-red-800' : 
                            scenario === 'high' ? 'bg-orange-100 text-orange-800' : 
                            'bg-blue-100 text-blue-800'}">
                        ${scenario.charAt(0).toUpperCase() + scenario.slice(1)}
                    </span>
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-900">${item.sv.toLocaleString()}</td>
                <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-900">${item.phong_may}</td>
                <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-900">${item.phong_to}</td>
                <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-900">${item.phong_nho}</td>
                <td class="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">${item.tong_phong}</td>
            `;
            tbody.appendChild(row);
        });
    });
}

async function handleExport() {
    const scenario = document.getElementById('exportScenario').value;
    
    try {
        const response = await fetch(`/download.csv?scenario=${scenario}`);
        
        if (response.ok) {
            const blob = await response.blob();
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `classroom_forecast_${scenario}.csv`;
            document.body.appendChild(a);
            a.click();
            window.URL.revokeObjectURL(url);
            document.body.removeChild(a);
        } else {
            const result = await response.json();
            showError(result.error || 'Lỗi tải file');
        }
        
    } catch (error) {
        showError('Lỗi tải file: ' + error.message);
    }
}

function showError(message) {
    const errorDiv = document.getElementById('errorDisplay');
    const errorMessage = document.getElementById('errorMessage');
    
    errorMessage.textContent = message;
    errorDiv.classList.remove('hidden');
    
    // Auto-hide after 10 seconds
    setTimeout(() => {
        hideError();
    }, 10000);
}

function hideError() {
    const errorDiv = document.getElementById('errorDisplay');
    errorDiv.classList.add('hidden');
}

// Utility function to format numbers
function formatNumber(num) {
    return new Intl.NumberFormat('vi-VN').format(num);
}

// Utility function to validate academic year format
function validateAcademicYear(namHoc) {
    const pattern = /^\d{4}-\d{4}$/;
    if (!pattern.test(namHoc)) {
        return false;
    }
    
    const years = namHoc.split('-').map(y => parseInt(y));
    return years[1] === years[0] + 1;
}

// Load shift summary data
async function loadShiftSummary() {
    try {
        const response = await fetch('/api/classroom-shift-summary');
        const result = await response.json();
        
        if (response.ok) {
            updateShiftSummary(result);
            updateShiftChart(result);
        } else {
            console.warn('Không thể tải dữ liệu ca học:', result.error);
        }
    } catch (error) {
        console.warn('Lỗi tải dữ liệu ca học:', error.message);
    }
}

// Update shift summary display
function updateShiftSummary(data) {
    // Update Ca 1 data
    document.getElementById('ca1-phong-may').textContent = data.ca1.phong_may;
    document.getElementById('ca1-phong-to').textContent = data.ca1.phong_to;
    document.getElementById('ca1-phong-nho').textContent = data.ca1.phong_nho;
    document.getElementById('ca1-tong-phong').textContent = data.ca1.tong_phong;
    document.getElementById('ca1-so-sv').textContent = data.ca1.so_sv.toLocaleString();
    
    // Update Ca 2 data
    document.getElementById('ca2-phong-may').textContent = data.ca2.phong_may;
    document.getElementById('ca2-phong-to').textContent = data.ca2.phong_to;
    document.getElementById('ca2-phong-nho').textContent = data.ca2.phong_nho;
    document.getElementById('ca2-tong-phong').textContent = data.ca2.tong_phong;
    document.getElementById('ca2-so-sv').textContent = data.ca2.so_sv.toLocaleString();
    
    // Update Total data
    document.getElementById('total-phong-may').textContent = data.total.phong_may;
    document.getElementById('total-phong-to').textContent = data.total.phong_to;
    document.getElementById('total-phong-nho').textContent = data.total.phong_nho;
    document.getElementById('total-tong-phong').textContent = data.total.tong_phong;
    document.getElementById('total-so-sv').textContent = data.total.so_sv.toLocaleString();
}

// Update shift chart
function updateShiftChart(data) {
    const ctx = document.getElementById('shiftChart').getContext('2d');
    
    // Destroy existing chart
    if (shiftChart) {
        shiftChart.destroy();
    }
    
    shiftChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: ['Phòng máy', 'Phòng to', 'Phòng nhỏ', 'Tổng phòng'],
            datasets: [
                {
                    label: 'Ca 1 (Sáng)',
                    data: [
                        data.ca1.phong_may,
                        data.ca1.phong_to,
                        data.ca1.phong_nho,
                        data.ca1.tong_phong
                    ],
                    backgroundColor: 'rgba(0, 53, 143, 0.8)',
                    borderColor: 'rgba(0, 53, 143, 1)',
                    borderWidth: 1
                },
                {
                    label: 'Ca 2 (Chiều)',
                    data: [
                        data.ca2.phong_may,
                        data.ca2.phong_to,
                        data.ca2.phong_nho,
                        data.ca2.tong_phong
                    ],
                    backgroundColor: 'rgba(243, 115, 32, 0.8)',
                    borderColor: 'rgba(243, 115, 32, 1)',
                    borderWidth: 1
                }
            ]
        },
        options: {
            responsive: true,
            scales: {
                x: {
                    stacked: false
                },
                y: {
                    stacked: false,
                    beginAtZero: true
                }
            },
            plugins: {
                title: {
                    display: true,
                    text: 'Phân bổ phòng học theo ca học'
                },
                legend: {
                    display: true,
                    position: 'top'
                }
            }
        }
    });
}

