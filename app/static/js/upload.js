// upload.js – Simple upload handler with full JSON display

document.addEventListener('DOMContentLoaded', function() {
    const form = document.getElementById('uploadForm');
    const fileInput = document.getElementById('fileInput');
    const progressBar = document.getElementById('progressBar');
    const resultDiv = document.getElementById('resultDiv');
    const resultContent = document.getElementById('resultContent');

    form.addEventListener('submit', async function(e) {
        e.preventDefault();

        // Reset UI
        resultDiv.style.display = 'none';
        progressBar.style.width = '0%';
        progressBar.textContent = '';

        const file = fileInput.files[0];
        if (!file) {
            alert('Please select a file.');
            return;
        }

        const formData = new FormData();
        formData.append('file', file);

        // Simulate progress bar
        let progress = 0;
        const interval = setInterval(() => {
            progress += 10;
            if (progress > 90) clearInterval(interval);
            progressBar.style.width = progress + '%';
            progressBar.textContent = progress + '%';
        }, 200);

        try {
            const response = await fetch('/upload/', {
                method: 'POST',
                body: formData
            });

            clearInterval(interval);
            progressBar.style.width = '100%';
            progressBar.textContent = '100%';

            const data = await response.json();

            if (response.ok) {
                // Display full JSON result
                resultDiv.style.display = 'block';
                resultDiv.className = 'alert alert-success alert-feedback';
                resultContent.innerHTML = `
                    <strong>✅ Success!</strong> Processed ${data.total_flows || 0} flows.
                    <br>Attacks detected: <strong>${data.attack_count || 0}</strong>
                    <pre>${JSON.stringify(data, null, 2)}</pre>
                `;
            } else {
                resultDiv.style.display = 'block';
                resultDiv.className = 'alert alert-danger alert-feedback';
                resultContent.textContent = 'Error: ' + (data.error || 'Unknown error');
            }
        } catch (err) {
            console.error('Upload error:', err);
            resultDiv.style.display = 'block';
            resultDiv.className = 'alert alert-danger alert-feedback';
            resultContent.textContent = 'Network error: ' + err.message;
        }
    });
});