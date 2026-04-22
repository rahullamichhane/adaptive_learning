// Main JavaScript for Adaptive Learning Platform

document.addEventListener("DOMContentLoaded", function () {
  // Initialize tooltips
  var tooltipTriggerList = [].slice.call(
    document.querySelectorAll('[data-bs-toggle="tooltip"]'),
  );
  var tooltipList = tooltipTriggerList.map(function (tooltipTriggerEl) {
    return new bootstrap.Tooltip(tooltipTriggerEl);
  });

  // Auto-dismiss alerts after 5 seconds
  setTimeout(function () {
    var alerts = document.querySelectorAll(".alert");
    alerts.forEach(function (alert) {
      var bsAlert = new bootstrap.Alert(alert);
      bsAlert.close();
    });
  }, 5000);

  // Form validation
  var forms = document.querySelectorAll(".needs-validation");
  Array.prototype.slice.call(forms).forEach(function (form) {
    form.addEventListener(
      "submit",
      function (event) {
        if (!form.checkValidity()) {
          event.preventDefault();
          event.stopPropagation();
        }
        form.classList.add("was-validated");
      },
      false,
    );
  });

  // Loader functionality
  window.showLoader = function () {
    var loader = document.getElementById("loader");
    if (loader) {
      loader.style.display = "flex";
    }
  };

  window.hideLoader = function () {
    var loader = document.getElementById("loader");
    if (loader) {
      loader.style.display = "none";
    }
  };

  // AJAX request helper
  window.makeAjaxRequest = function (
    url,
    method,
    data,
    successCallback,
    errorCallback,
  ) {
    showLoader();

    fetch(url, {
      method: method,
      headers: {
        "Content-Type": "application/json",
        "X-CSRFToken": getCookie("csrftoken"),
      },
      body: JSON.stringify(data),
    })
      .then((response) => response.json())
      .then((data) => {
        hideLoader();
        if (successCallback) successCallback(data);
      })
      .catch((error) => {
        hideLoader();
        console.error("Error:", error);
        if (errorCallback) errorCallback(error);
        else showError("An error occurred. Please try again.");
      });
  };

  // Get CSRF token
  function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== "") {
      const cookies = document.cookie.split(";");
      for (let i = 0; i < cookies.length; i++) {
        const cookie = cookies[i].trim();
        if (cookie.substring(0, name.length + 1) === name + "=") {
          cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
          break;
        }
      }
    }
    return cookieValue;
  }

  // Show error message
  window.showError = function (message) {
    const errorDiv = document.createElement("div");
    errorDiv.className = "alert alert-danger alert-dismissible fade show";
    errorDiv.innerHTML = `
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;
    document.querySelector("main").prepend(errorDiv);

    setTimeout(() => {
      errorDiv.remove();
    }, 5000);
  };

  // Show success message
  window.showSuccess = function (message) {
    const successDiv = document.createElement("div");
    successDiv.className = "alert alert-success alert-dismissible fade show";
    successDiv.innerHTML = `
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;
    document.querySelector("main").prepend(successDiv);

    setTimeout(() => {
      successDiv.remove();
    }, 5000);
  };

  // Confirm dialog
  window.confirmAction = function (message, callback) {
    if (confirm(message)) {
      callback();
    }
  };
});

// Chart.js initialization for analytics
function initializePerformanceChart(elementId, labels, data) {
  const ctx = document.getElementById(elementId).getContext("2d");
  return new Chart(ctx, {
    type: "bar",
    data: {
      labels: labels,
      datasets: [
        {
          label: "Performance Score",
          data: data,
          backgroundColor: "rgba(74, 144, 226, 0.6)",
          borderColor: "rgba(74, 144, 226, 1)",
          borderWidth: 1,
        },
      ],
    },
    options: {
      responsive: true,
      scales: {
        y: {
          beginAtZero: true,
          max: 100,
          title: {
            display: true,
            text: "Score (%)",
          },
        },
      },
      plugins: {
        legend: {
          position: "top",
        },
        tooltip: {
          callbacks: {
            label: function (context) {
              return `Score: ${context.raw}%`;
            },
          },
        },
      },
    },
  });
}

// Game-specific functions
class MathGame {
  constructor(containerId) {
    this.container = document.getElementById(containerId);
    this.score = 0;
    this.currentProblem = 0;
    this.problems = [];
  }

  loadProblems(problems) {
    this.problems = problems;
    this.displayProblem();
  }

  displayProblem() {
    if (this.currentProblem < this.problems.length) {
      const problem = this.problems[this.currentProblem];
      this.container.innerHTML = `
                <div class="game-container">
                    <h3>Problem ${this.currentProblem + 1} of ${this.problems.length}</h3>
                    <div class="question-card">
                        <h4 class="text-center mb-4">${problem.problem}</h4>
                        <div class="text-center">
                            <input type="number" id="answer-input" class="form-control w-50 mx-auto mb-3" placeholder="Enter your answer">
                            <button onclick="mathGame.checkAnswer()" class="btn btn-primary">Submit Answer</button>
                        </div>
                    </div>
                    <div class="mt-3">
                        <div class="progress">
                            <div class="progress-bar" style="width: ${(this.currentProblem / this.problems.length) * 100}%"></div>
                        </div>
                        <p class="text-center mt-2">Score: ${this.score}</p>
                    </div>
                </div>
            `;

      // Focus on input
      document.getElementById("answer-input").focus();
    } else {
      this.endGame();
    }
  }

  checkAnswer() {
    const userAnswer = parseFloat(
      document.getElementById("answer-input").value,
    );
    const correctAnswer = this.problems[this.currentProblem].answer;

    if (Math.abs(userAnswer - correctAnswer) < 0.01) {
      this.score += 10;
      showSuccess("Correct! +10 points");
    } else {
      showError(`Incorrect. The correct answer was ${correctAnswer}`);
    }

    this.currentProblem++;
    this.displayProblem();
  }

  endGame() {
    this.container.innerHTML = `
            <div class="game-container text-center">
                <h2>Game Complete!</h2>
                <p class="lead">Your final score: ${this.score}</p>
                <button onclick="location.reload()" class="btn btn-primary">Play Again</button>
                <button onclick="window.location.href='/dashboard/student/'" class="btn btn-secondary">Return to Dashboard</button>
            </div>
        `;

    // Submit score to server
    makeAjaxRequest(
      "/games/submit-score/",
      "POST",
      {
        game_id: this.gameId,
        score: this.score,
      },
      function (data) {
        console.log("Score submitted:", data);
      },
    );
  }
}

// Initialize math game
window.mathGame = null;
window.initMathGame = function (problems, gameId) {
  mathGame = new MathGame("game-container");
  mathGame.gameId = gameId;
  mathGame.loadProblems(problems);
};
