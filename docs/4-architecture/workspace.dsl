workspace "University Equipment Loan System" "Students request equipment loans, and lab assistants review requests and record returns." {

    model {
        student = person "Student" "Finds available equipment and submits a loan request"
        assistant = person "Lab Assistant" "Reviews loan requests and records equipment returns"

        loanSystem = softwareSystem "University Equipment Loan System" "Records and manages university equipment loans" {
            webApp = container "Web App" "Students request equipment; lab assistants review requests and record returns" "HTML, JavaScript" "Browser"
            api = container "API" "Enforces eligibility, availability, and loan state rules" "Python / HTTP JSON"
            database = container "Database" "Stores students, equipment, requests, and queued notifications" "SQLite" "Database"
        }

        email = softwareSystem "University E-mail Service" "Delivers loan request and decision notifications" "External"

        student -> webApp "Browses equipment and requests loans"
        assistant -> webApp "Reviews requests and records returns"
        webApp -> api "Calls" "JSON/HTTP"
        api -> database "Reads and writes" "SQL"
        api -> email "Sends notifications through" "HTTPS"
    }

    views {
        systemContext loanSystem "context" {
            include *
            autolayout tb
        }
        container loanSystem "containers" {
            include *
            autolayout tb
        }
        styles {
            element "Person" {
                shape Person
                background #08427b
                color #ffffff
            }
            element "Software System" {
                background #1168bd
                color #ffffff
            }
            element "External" {
                background #8a8a8a
                color #ffffff
            }
            element "Container" {
                background #438dd5
                color #ffffff
            }
            element "Database" {
                shape Cylinder
            }
            element "Browser" {
                shape WebBrowser
            }
        }
    }
}
