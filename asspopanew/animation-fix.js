// Автоматическое управление классом 'active' для расширённого контейнера
(function() {
    // Ждём загрузки DOM
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', initAnimationFix);
    } else {
        initAnimationFix();
    }

    function initAnimationFix() {
        // Ищем кнопку закрытия и контейнер с кнопками
        const closeButton = document.querySelector('.jWycwI button');
        const expandedContainer = document.querySelector('.hEiwUa');
        const multiButtonView = document.querySelector('.dBWioX');

        if (!closeButton || !expandedContainer) {
            console.warn('Could not find required elements for animation fix');
            return;
        }

        // Флаг для отслеживания состояния
        let isExpanded = false;

        // Функция для переключения состояния
        function toggleExpanded() {
            isExpanded = !isExpanded;
            
            if (isExpanded) {
                expandedContainer.classList.add('active');
            } else {
                expandedContainer.classList.remove('active');
            }
        }

        // Обработчик для кнопки закрытия
        closeButton.addEventListener('click', function(e) {
            e.preventDefault();
            e.stopPropagation();
            toggleExpanded();
        });

        // Обработчик для кнопок в развёрнутом меню
        const expandedButtons = expandedContainer.querySelectorAll('.cgHxYK');
        expandedButtons.forEach(function(btn) {
            btn.addEventListener('click', function() {
                // Закрываем меню после клика
                setTimeout(function() {
                    isExpanded = false;
                    expandedContainer.classList.remove('active');
                }, 200);
            });
        });

        // Обработчик для основной кнопки (может быть альтернативным способом открытия)
        const mainButton = multiButtonView.querySelector('.dBWioX');
        if (mainButton && mainButton !== closeButton) {
            mainButton.addEventListener('click', function(e) {
                if (e.target !== closeButton && !closeButton.contains(e.target)) {
                    toggleExpanded();
                }
            });
        }
    }
})();
